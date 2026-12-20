from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.accounts.permissions import require
from apps.accounts.services import students
from apps.inventory.models import Ingredient, Movement, Prediction
from apps.meals.services import lock
from ml.predict import estimate


def forecast(meal):
    booked = meal.bookings.filter(attending=True).count()
    expected, method = estimate(meal.day, meal.slot_id, booked)
    # Every confirmed student must be able to eat. Reserve is optional.
    extra = min(max(0, students().count() - booked), (booked * 3 + 99) // 100)
    return dict(
        meal=meal,
        bookings=booked,
        expected=expected,
        planned=booked + extra,
        method=method,
    )


def quantities(meal, count):
    for row in meal.portions.select_related("item").order_by("item_id"):
        row.need = row.per_person * count
        row.expired = row.item.expiry and row.item.expiry < meal.day
        row.short = max(Decimal(0), row.need - (0 if row.expired else row.item.stock))
        row.cost = row.short * row.item.price
        yield row


@transaction.atomic
def deduct(staff, pk, plan_id):
    meal = lock(pk)
    require(
        meal.day == timezone.localdate() and not hasattr(meal, "waste"),
        "Deduct stock for an open meal today.",
    )
    plan = Prediction.objects.filter(meal=meal).last()
    require(
        plan
        and plan.pk == plan_id
        and plan.bookings == meal.bookings.filter(attending=True).count(),
        "Save a fresh plan first.",
    )
    require(
        plan.planned and not Movement.objects.filter(meal=meal).exists(),
        "No portions planned or already deducted.",
    )
    list(
        Ingredient.objects.select_for_update().filter(portion__meal=meal).order_by("pk")
    )
    rows = list(quantities(meal, plan.planned))
    require(
        rows and all(not r.short for r in rows),
        "Check ingredients and shortage before deducting.",
    )
    for r in rows:
        change(staff, r.item_id, -r.need, meal)


@transaction.atomic
def change(staff, pk, delta, meal=None):
    item = Ingredient.objects.select_for_update().get(pk=pk)
    require(
        delta and item.stock + delta >= 0 and item.stock + delta < 1000000000,
        "Check the quantity and available stock.",
    )
    item.stock += delta
    item.save(update_fields=["stock"])
    Movement.objects.create(item=item, staff=staff, delta=delta, meal=meal)
