from django.contrib import admin
from django.utils import timezone
from apps.accounts.admin import KeepHistory, ReadOnly
from apps.meals.models import Meal, Schedule


@admin.register(Schedule)
class Times(KeepHistory):
    list_display = ["kind", "serve_start", "booking_cutoff", "serve_end", "feedback_start", "feedback_end"]
    fields = ["kind", "serve_start", "serve_end", "booking_cutoff", "feedback_start", "feedback_end"]
    readonly_fields = ["booking_cutoff"]

    def get_readonly_fields(self, request, obj=None):
        return ["booking_cutoff", "kind"] if obj else ["booking_cutoff"]

    def has_add_permission(self, request):
        return False  # The three meal kinds are established by migration.


@admin.register(Meal)
class MealAdmin(ReadOnly):
    list_display = ["day", "slot", "name", "cost"]
    list_filter = ["day", "slot"]
    search_fields = ["name"]

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

    def has_delete_permission(self, request, obj=None):
        # Safe deletion only for an unused future/open menu.
        if not request.user.is_superuser:
            return False
        if obj is None:
            return True
        return ((obj.day > timezone.localdate() or obj.opened("book")) and not obj.bookings.exists()
                and not obj.portions.exists() and not obj.movement_set.exists() and not obj.prediction_set.exists()
                and not obj.reminders.exists() and not hasattr(obj, "waste"))
