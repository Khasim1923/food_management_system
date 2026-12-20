from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.accounts.permissions import access, require
from apps.accounts.services import back, say
from apps.bookings.forms import BookingChoiceForm, ServeMealForm
from apps.bookings.models import Booking
from apps.bookings.consumption import monthly_summary
from apps.bookings.services import choose, mark
from apps.meals.services import kitchen_data


@access("student")
@require_POST
def book(r, pk):
    form = BookingChoiceForm(r.POST)
    require(form.is_valid(), "Choose book or skip.")
    yes = form.cleaned_data["choice"] == "yes"
    choose(r.user, pk, yes, form.cleaned_data["category"])
    messages.success(
        r,
        (
            say(r, "Meal booked.", "బుకింగ్ అయింది.")
            if yes
            else say(r, "Meal skipped.", "ఈ భోజనం వద్దని నమోదు చేశాం.")
        ),
    )
    return back(r)


@access("student")
def history(r):
    rows = (
        Booking.objects.filter(student=r.user)
        .select_related("meal__slot", "attendance__feedback")
        .order_by("-meal__day", "-meal__slot_id")
    )
    return render(r, "bookings/history.html", {"rows": rows})


@access("student")
def consumption(r):
    return render(r, "bookings/consumption.html", monthly_summary(r.user, r.GET.get("month")))


@access("kitchen")
def serve(r):
    ctx = kitchen_data(r)
    m = ctx["m"]
    if r.method == "POST" and m:
        form = ServeMealForm(r.POST)
        require(
            form.is_valid() and form.cleaned_data["meal"] == m.pk,
            "Select the meal again.",
        )
        student = mark(r.user, m.pk, form.cleaned_data["booking"])
        messages.success(r, student + " · " + say(r, "Marked as served", "వడ్డించారు"))
        return redirect(reverse("serve") + "?" + ctx["params"])
    q = r.GET.get("q", "").strip()[:150]
    rows = []
    if m:
        rows = (
            m.bookings.filter(attending=True)
            .select_related("student", "attendance")
            .order_by("student__username")
        )
        if q:
            if q.upper().startswith("SF-") and q[3:].isdigit() and len(q[3:]) <= 12:
                rows = rows.filter(pk=int(q[3:]))
            else:
                rows = rows.filter(
                    Q(student__username__icontains=q)
                    | Q(student__first_name__icontains=q)
                    | Q(student__last_name__icontains=q)
                )
        ctx["opened"] = m.opened("serve")
        ctx["window"] = m.window("serve")
    return render(r, "bookings/serve.html", dict(**ctx, bookings=rows, q=q))
