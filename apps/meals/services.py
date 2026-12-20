from datetime import date, timedelta
from urllib.parse import urlencode

from django.db.models import Count, Q
from django.utils import timezone

from apps.bookings.models import Booking
from apps.meals.models import Meal


def selected(r, default=None):
    try:
        day = date.fromisoformat(r.GET.get("day", ""))
        if abs((day - timezone.localdate()).days) < 3650:
            return day
    except ValueError:
        pass
    return default or timezone.localdate()


def meals():
    return (
        Meal.objects.select_related("slot", "waste")
        .annotate(
            booked=Count("bookings", filter=Q(bookings__attending=True)),
            veg=Count("bookings", filter=Q(bookings__attending=True, bookings__category="veg")),
            nonveg=Count("bookings", filter=Q(bookings__attending=True, bookings__category="nonveg")),
            skipped=Count("bookings", filter=Q(bookings__attending=False)),
            collected=Count("bookings__attendance"),
        )
        .order_by("day", "slot_id")
    )


def cards(user, start, end):
    rows = list(meals().filter(day__range=(start, end)))
    choices = (
        {
            b.meal_id: b
            for b in Booking.objects.filter(student=user, meal__in=rows).select_related(
                "attendance__feedback"
            )
        }
        if not user.kitchen
        else {}
    )
    now = timezone.now()
    for m in rows:
        b = choices.get(m.pk)
        m.choice = b
        m.left = 3 - (b.attempts if b else 0)
        m.eaten = bool(b and hasattr(b, "attendance"))
        m.begin, m.end = m.window("book")
        m.available = m.opened("book", now) and not m.eaten
        m.next_open = now < m.begin and not m.available
        m.reminder_due = m.available and b is None and m.end - timedelta(minutes=30) <= now < m.end
        m.nonveg_allowed = m.day.weekday() in (2, 6) and bool(m.nonveg_name)
        m.can_rate = (
            m.eaten and m.opened("feedback") and not hasattr(b.attendance, "feedback")
        )
    return rows


def lock(pk):
    return Meal.objects.select_for_update().get(pk=pk)


def kitchen_data(r):
    day = selected(r)
    rows = list(meals().filter(day=day))
    current = next((m for m in rows if str(m.pk) == r.GET.get("meal")), None)
    if not current and rows:
        now = timezone.localtime().time()
        current = next((m for m in rows if now < m.slot.serve_end), rows[-1])
    return dict(
        day=day,
        rows=rows,
        m=current,
        params=urlencode({"day": day, "meal": current.pk if current else ""}),
    )
