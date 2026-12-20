from calendar import monthrange
from datetime import date
from django.db.models import Count, Q
from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import Attendance


def month_bounds(value=None, now=None):
    now = now or timezone.now()
    today = timezone.localdate(now)
    start = today.replace(day=1)
    if value:
        try:
            candidate = date.fromisoformat(value + "-01")
            if candidate <= start:
                start = candidate
        except (ValueError, TypeError):
            pass
    end = min(today, start.replace(day=monthrange(start.year, start.month)[1]))
    return start, end


def monthly_summary(student, value=None, now=None):
    now = now or timezone.now()
    start, end = month_bounds(value, now)
    served = Attendance.objects.filter(
        booking__student=student, booking__meal__day__range=(start, end), served__lte=now,
    ).select_related("booking__meal__slot").order_by("-booking__meal__day", "-booking__meal__slot_id")
    totals = served.aggregate(
        total=Count("pk"),
        breakfast=Count("pk", filter=Q(booking__meal__slot_id=1)),
        lunch=Count("pk", filter=Q(booking__meal__slot_id=2)),
        dinner=Count("pk", filter=Q(booking__meal__slot_id=3)),
    )
    return dict(start=start, end=end, selected_month=start.strftime("%Y-%m"),
                current_month=timezone.localdate(now).strftime("%Y-%m"), served_rows=served, **totals)


def admin_monthly_counts(value=None, now=None):
    now = now or timezone.now()
    start, end = month_bounds(value, now)
    # Include inactive students so their historical records remain visible.
    scope = Q(booking__meal__day__range=(start, end), booking__attendance__served__lte=now)
    users = User.objects.filter(role="student", is_superuser=False).annotate(
        total=Count("booking__attendance", filter=scope),
        breakfast=Count("booking__attendance", filter=scope & Q(booking__meal__slot_id=1)),
        lunch=Count("booking__attendance", filter=scope & Q(booking__meal__slot_id=2)),
        dinner=Count("booking__attendance", filter=scope & Q(booking__meal__slot_id=3)),
    ).order_by("username")
    return dict(start=start, end=end, selected_month=start.strftime("%Y-%m"),
                current_month=timezone.localdate(now).strftime("%Y-%m"), monthly_students=users)
