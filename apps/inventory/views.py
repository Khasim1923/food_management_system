from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.accounts.permissions import RuleError, access, require
from apps.accounts.services import say
from apps.inventory.forms import ItemForm, PortionForm
from apps.inventory.models import Ingredient, Movement, Portion, Prediction
from apps.inventory.services import (
    change,
    deduct,
)
from apps.inventory.services import forecast as predict_demand
from apps.inventory.services import quantities
from apps.meals.services import kitchen_data, lock


def number(v):
    return int(v) if v and v.isascii() and v.isdigit() and len(v) < 12 else 0


@access("kitchen")
@transaction.atomic
def plan(r):
    ctx = kitchen_data(r)
    m = ctx["m"]
    form = PortionForm()
    if m:
        if r.method == "POST":
            require(str(m.pk) == r.POST.get("meal"), "Select a meal.")
            m = lock(m.pk)
            require(
                m.day >= timezone.localdate()
                and not hasattr(m, "waste")
                and not m.movement_set.exists(),
                "This plan is locked.",
            )
            action = r.POST.get("action")
            if action == "save":
                Prediction.objects.create(**predict_demand(m))
            elif action == "use":
                deduct(r.user, m.pk, number(r.POST.get("id")))
            elif action == "portion":
                form = PortionForm(r.POST)
                require(
                    form.is_valid(),
                    "Choose an ingredient and enter quantity per person.",
                )
                Portion.objects.update_or_create(
                    meal=m,
                    item=form.cleaned_data["item"],
                    defaults={"per_person": form.cleaned_data["per_person"]},
                )
            elif action == "remove":
                Portion.objects.filter(pk=number(r.POST.get("id")), meal=m).delete()
            else:
                raise Http404
            messages.success(r, say(r, "Saved successfully.", "సేవ్ అయింది."))
            return redirect(r.get_full_path())
        saved = m.prediction_set.last()
        locked = (
            m.movement_set.exists()
            or m.day < timezone.localdate()
            or hasattr(m, "waste")
        )
        forecast = saved if locked and saved else Prediction(**predict_demand(m))
        portions = list(quantities(m, forecast.planned))
        ctx.update(
            f=forecast,
            portions=portions,
            locked=locked,
            saved=saved,
            reserve=forecast.planned - forecast.bookings,
            short=sum(p.cost for p in portions),
            can_use=bool(
                saved
                and saved.bookings == forecast.bookings
                and saved.planned == forecast.planned
                and portions
                and not any(p.short for p in portions)
                and forecast.planned
            ),
        )
    if r.session.get("te"):
        form.fields["item"].label = "సరుకు"
        form.fields["per_person"].label = "ఒక్కరికి కావలసిన పరిమాణం"
        form.fields["per_person"].help_text = (
            "కిలోలు, లీటర్లు లేదా సంఖ్యలో రాయండి. 150 గ్రాములు = 0.150 కిలోలు."
        )
    return render(r, "inventory/plan.html", dict(**ctx, form=form))


@access("kitchen")
def stock(r):
    form = ItemForm()
    if r.method == "POST":
        if "item" in r.POST:
            try:
                qty = forms.DecimalField(
                    max_digits=11, decimal_places=3, min_value=0
                ).clean(r.POST.get("qty"))
            except ValidationError:
                raise RuleError(
                    "Enter a positive quantity with up to three decimal places."
                )
            change(
                r.user,
                number(r.POST.get("item")),
                qty if r.POST.get("action") == "in" else -qty,
            )
            messages.success(r, say(r, "Stock updated.", "నిల్వ మార్చబడింది."))
            return redirect("stock")
        form = ItemForm(r.POST)
        if form.is_valid():
            form.save()
            return redirect("stock")
    if r.session.get("te"):
        for field, label in zip(
            form.fields.values(),
            ["సరుకు పేరు", "యూనిట్", "యూనిట్ ధర (₹)", "కనీస నిల్వ", "గడువు తేదీ"],
        ):
            field.label = label
        form.fields["expiry"].help_text = "నిల్వలో ముందుగా గడువు ముగిసే తేదీ"
    return render(
        r,
        "inventory/stock.html",
        dict(
            form=form,
            items=Ingredient.objects.all(),
            moves=Movement.objects.select_related("item", "staff").order_by("-pk")[:30],
        ),
    )
