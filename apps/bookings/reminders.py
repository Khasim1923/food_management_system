"""Booking reminders; database audit records + optional real SMS.

The sender is intentionally a separate worker, not part of a web request.
"""
import json
import re
from datetime import timedelta
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import Booking, MealReminder
from apps.meals.models import Meal

FAST2SMS_URL = "https://www.fast2sms.com/dev/bulkV2"


def delivery_mode():
    mode = settings.SMS_MODE
    if mode not in {"off", "console", "fast2sms"}:
        raise ValueError("SMS_MODE must be off, console, or fast2sms.")
    if mode == "fast2sms" and not (
        settings.FAST2SMS_API_KEY
        and re.fullmatch(r"[A-Za-z0-9]{3,6}", settings.FAST2SMS_SENDER_ID)
        and re.fullmatch(r"[0-9]+", settings.FAST2SMS_MESSAGE_ID)
    ):
        raise ValueError("Live Fast2SMS requires API key, approved sender ID, and numeric Message ID.")
    return mode


def due_meals(at=None):
    at = at or timezone.now()
    for meal in Meal.objects.filter(day=timezone.localdate(at)).select_related("slot", "waste"):
        _, deadline = meal.window("book")
        if meal.opened("book", at) and deadline - timedelta(minutes=30) <= at < deadline:
            yield meal


def pending_students(meal):
    return User.objects.filter(role="student", is_superuser=False, is_active=True).exclude(
        booking__meal=meal
    ).exclude(meal_reminders__meal=meal).order_by("pk")


@transaction.atomic
def claim(meal_id, student_id, mode):
    # Use the same meal row lock as booking updates, then claim this unique reminder.
    # This prevents duplicate notifications even if multiple workers are running.
    meal = Meal.objects.select_for_update().get(pk=meal_id)
    student = User.objects.select_for_update().get(pk=student_id)
    now = timezone.now()
    _, deadline = meal.window("book")
    if not (
        student.is_active and student.role == "student" and not student.is_superuser
        and meal.opened("book", now) and deadline - timedelta(minutes=30) <= now < deadline
    ):
        return None
    if Booking.objects.filter(student=student, meal=meal).exists():
        return None

    eligible = student.sms_reminders_enabled and bool(re.fullmatch(r"[0-9]{10}", student.contact_number))
    if not eligible:
        status = "no_contact"
    elif mode == "console":
        status = "logged"
    elif mode == "fast2sms":
        status = "sending"
    else:
        status = "in_app"
    record, created = MealReminder.objects.get_or_create(
        student=student, meal=meal, defaults={"deadline": deadline, "sms_status": status},
    )
    if not created:
        return None
    return record, student.contact_number, meal.kind


def fast2sms_send(record, number, meal_kind):
    # The approved DLT message must contain exactly two variables in this order:
    # meal kind and local booking deadline.
    cutoff = timezone.localtime(record.deadline).strftime("%I:%M %p").lstrip("0")
    payload = {
        "route": "dlt",
        "sender_id": settings.FAST2SMS_SENDER_ID,
        "message": int(settings.FAST2SMS_MESSAGE_ID),
        "variables_values": f"{meal_kind}|{cutoff}",
        "numbers": number,
        "udf1": f"mealreminder-{record.pk}",
    }
    request = Request(
        FAST2SMS_URL, data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": settings.FAST2SMS_API_KEY, "Content-Type": "application/json",
                 "Accept": "application/json"}, method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read(65536))
        if not isinstance(data, dict):
            return "unknown", ""
        if data.get("return") is True:
            return "accepted", str(data.get("request_id", ""))[:120]
        if data.get("return") is False:
            return "failed", ""
        return "unknown", ""
    except HTTPError as exc:
        # A server/timeout failure can be ambiguous. Never automatically retry.
        return ("failed" if 400 <= exc.code < 500 and exc.code not in (408, 429) else "unknown"), ""
    except (URLError, TimeoutError, OSError, ValueError):
        return "unknown", ""


def run_once(write=print):
    mode = delivery_mode()
    stats = {"created": 0, "logged": 0, "accepted": 0, "failed": 0, "unknown": 0, "in_app": 0, "no_contact": 0}
    for meal in due_meals():
        for student_id in pending_students(meal).values_list("pk", flat=True).iterator():
            claimed = claim(meal.pk, student_id, mode)
            if not claimed:
                continue
            record, number, kind = claimed
            stats["created"] += 1
            status = record.sms_status
            if status == "logged":
                write(f"DEMO: {kind} reminder for ******{number[-4:]} — no SMS transmitted.")
            if status == "sending":
                # Recheck eligibility immediately before making the request. Avoid late SMS.
                current = Meal.objects.select_related("slot", "waste").get(pk=meal.pk)
                current_student = User.objects.get(pk=student_id)
                now = timezone.now()
                _, current_deadline = current.window("book")
                if not (
                    current.opened("book", now) and current_deadline == record.deadline
                    and current_student.is_active and current_student.role == "student" and not current_student.is_superuser
                    and current_student.sms_reminders_enabled and current_student.contact_number == number
                ) or Booking.objects.filter(student_id=student_id, meal_id=meal.pk).exists():
                    status, request_id = "in_app", ""
                else:
                    status, request_id = fast2sms_send(record, number, kind)
                record.sms_status = status
                record.provider_request_id = request_id
                if status == "accepted":
                    record.sent_at = timezone.now()
                record.save(update_fields=["sms_status", "provider_request_id", "sent_at"])
            stats[status] += 1
    return stats
