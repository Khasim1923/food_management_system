from django.conf import settings
from django.db import models


class Booking(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    meal = models.ForeignKey(
        "meals.Meal", on_delete=models.PROTECT, related_name="bookings"
    )
    attending = models.BooleanField()
    category = models.CharField(max_length=8, choices=[("veg", "Veg"), ("nonveg", "Non-Veg")], default="veg")

    @property
    def pass_code(self):
        return f"SF-{self.pk:06d}"
    attempts = models.PositiveSmallIntegerField(default=1)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["student", "meal"], name="one_choice"),
            models.CheckConstraint(
                condition=models.Q(attempts__range=(1, 3)), name="three_choices"
            ),
        ]

    def __str__(self):
        return f"{self.student} • {self.meal}"


class Attendance(models.Model):
    booking = models.OneToOneField(
        Booking, on_delete=models.PROTECT, related_name="attendance"
    )
    staff = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    served = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.booking)


class MealReminder(models.Model):
    STATUSES = [
        ("in_app", "In-app only"), ("no_contact", "No valid contact / SMS disabled"),
        ("logged", "Local demo – not sent"), ("sending", "Sending / outcome unknown"),
        ("accepted", "Accepted by SMS gateway"), ("failed", "Gateway rejected"),
        ("unknown", "Unknown gateway outcome"),
    ]
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="meal_reminders")
    meal = models.ForeignKey("meals.Meal", on_delete=models.PROTECT, related_name="reminders")
    deadline = models.DateTimeField()
    created = models.DateTimeField(auto_now_add=True)
    sms_status = models.CharField(max_length=16, choices=STATUSES, default="in_app")
    provider_request_id = models.CharField(max_length=120, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created"]
        constraints = [models.UniqueConstraint(fields=["student", "meal"], name="one_meal_reminder")]

    def __str__(self):
        return f"{self.student} • {self.meal} • {self.sms_status}"
