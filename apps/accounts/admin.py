from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.models import User

admin.site.site_header = "Smart Food Management System · Administration"
admin.site.site_title = "Smart Food Management System"


@admin.register(User)
class Accounts(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Smart Food Management System", {"fields": ("role", "allergies", "contact_number", "sms_reminders_enabled")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Smart Food Management System",
            {"fields": ("role", "first_name", "last_name", "contact_number", "sms_reminders_enabled")},
        ),
    )
    list_display = ["username", "first_name", "role", "contact_number", "sms_reminders_enabled", "is_active", "is_superuser"]
    list_filter = ["role", "is_active", "is_superuser", "sms_reminders_enabled"]
    search_fields = ("username", "first_name", "last_name", "contact_number")

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

    def has_delete_permission(self, request, obj=None):
        if not (request.user.is_superuser and super().has_delete_permission(request, obj)):
            return False
        if obj is None:
            return True
        # Never delete an administrator or anyone with related operational history.
        return not (obj.is_superuser or obj.pk == request.user.pk or obj.booking_set.exists()
                    or obj.attendance_set.exists() or obj.waste_set.exists() or obj.movement_set.exists()
                    or obj.meal_reminders.exists())


class KeepHistory(admin.ModelAdmin):
    def has_delete_permission(self, request, obj=None):
        return False


class ReadOnly(KeepHistory):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
