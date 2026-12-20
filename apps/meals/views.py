from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.accounts.permissions import access
from apps.accounts.services import say
from apps.meals.forms import MenuForm
from apps.meals.models import Meal, Schedule
from apps.meals.services import cards, selected


@login_required
def menus(r):
    start = timezone.localdate()
    day = selected(r)
    if day < start or day >= start + timedelta(days=7):
        day = start
    rows = cards(r.user, day, day)
    slots = [
        (slot, next((m for m in rows if m.slot_id == slot.pk), None))
        for slot in Schedule.objects.order_by("pk")
    ]
    return render(
        r,
        "meals/menus.html",
        dict(
            rows=rows,
            slots=slots,
            day=day,
            days=[start + timedelta(days=i) for i in range(7)],
        ),
    )


@access("kitchen")
@transaction.atomic
def edit(r, slot):
    day = selected(r)
    schedule = get_object_or_404(Schedule, pk=slot)
    if not timezone.localdate() <= day <= timezone.localdate() + timedelta(days=6):
        raise Http404
    meal = Meal.objects.select_for_update().filter(slot=schedule, day=day).first()
    if meal and (
        meal.bookings.filter(attendance__isnull=False).exists()
        or hasattr(meal, "waste")
        or meal.movement_set.exists()
    ):
        messages.error(
            r,
            "This meal is locked because service, stock use or reporting has started.",
        )
        return redirect(reverse("menus") + f"?day={day}")
    form = MenuForm(r.POST if r.method == "POST" else None, instance=meal)
    if r.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if obj.nonveg_name and day.weekday() not in (2, 6):
            form.add_error("nonveg_name", "Non-Veg can be published on Wednesday or Sunday only.")
            return render(r, "meals/edit.html", dict(form=form, day=day, slot=schedule))
        obj.day, obj.slot = day, schedule
        obj.save()
        messages.success(r, say(r, "Menu published.", "మెనూ సేవ్ అయింది."))
        return redirect(reverse("menus") + f"?day={day}")
    if r.session.get("te"):
        for field, label in zip(
            form.fields.values(), ["ప్రధాన వంటకం", "ఇతర వంటకాలు", "ఒక్కరికి ఖర్చు (₹)"]
        ):
            field.label = label
    return render(r, "meals/edit.html", dict(form=form, day=day, slot=schedule))
