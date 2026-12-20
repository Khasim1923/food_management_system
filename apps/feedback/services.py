from django.db import transaction

from apps.accounts.permissions import require
from apps.bookings.models import Attendance
from apps.meals.services import lock


@transaction.atomic
def review(user, pk, form):
    meal = lock(pk)
    a = Attendance.objects.filter(booking__student=user, booking__meal=meal).first()
    require(
        a and meal.opened("feedback"),
        "Feedback needs a served meal and an open feedback window.",
    )
    require(not hasattr(a, "feedback"), "Feedback already saved.")
    obj = form.save(commit=False)
    obj.attendance = a
    obj.save()
