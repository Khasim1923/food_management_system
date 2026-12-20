from django.db import transaction

from apps.accounts.permissions import require
from apps.bookings.models import Attendance, Booking
from apps.meals.services import lock


@transaction.atomic
def choose(user, pk, yes, category="veg"):
    meal = lock(pk)
    require(not user.kitchen and meal.opened("book"), "Booking is closed. You can book only on the meal date, before the two-hour cutoff.")
    category = category or "veg"
    require(category == "veg" or (category == "nonveg" and meal.day.weekday() in (2, 6) and bool(meal.nonveg_name)), "Non-Veg is available on Wednesday and Sunday only.")
    if not yes:
        category = "veg"
    b = Booking.objects.filter(student=user, meal=meal).first()
    if b:
        require(not hasattr(b, "attendance"), "Meal already served.")
        require(b.attending != yes or b.category != category, "Your choice is already saved.")
        require(b.attempts < 3, "All three choices have been used.")
        b.attempts += 1
        b.attending = yes
    else:
        b = Booking(student=user, meal=meal, attending=yes)
    b.category = category
    b.save()


@transaction.atomic
def mark(staff, pk, booking):
    meal = lock(pk)
    require(staff.kitchen and meal.opened("serve"), "Serving is closed.")
    b = Booking.objects.filter(
        pk=booking, meal=meal, attending=True, student__is_active=True
    ).first()
    require(b, "No active booking for this student and meal.")
    _, created = Attendance.objects.get_or_create(booking=b, defaults={"staff": staff})
    require(created, "Already served. No second entry was made.")
    return b.student.display
