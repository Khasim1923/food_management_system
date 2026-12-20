from django.contrib import admin

from apps.accounts.admin import ReadOnly
from apps.bookings.models import Attendance, Booking, MealReminder

admin.site.register([Booking, Attendance], ReadOnly)

@admin.register(MealReminder)
class ReminderAdmin(ReadOnly):
    list_display = ["student", "meal", "deadline", "sms_status", "sent_at", "provider_request_id"]
    list_filter = ["sms_status", "meal__day"]
    search_fields = ["student__username", "meal__name", "provider_request_id"]
    readonly_fields = ["student", "meal", "deadline", "created", "sms_status", "sent_at", "provider_request_id"]
