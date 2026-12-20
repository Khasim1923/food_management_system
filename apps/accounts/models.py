from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator


class User(AbstractUser):
    role = models.CharField(
        max_length=8,
        choices=[("student", "Student"), ("kitchen", "Kitchen staff")],
        default="student",
    )

    allergies = models.CharField(max_length=200, blank=True, help_text="Optional; visible only to authorized kitchen staff.")

    contact_number = models.CharField(
        max_length=10, blank=True,
        validators=[RegexValidator(r"\A[0-9]{10}\Z", "Enter exactly 10 digits, without a country code.")],
        help_text="Enter 10 digits only, without +91, spaces or dashes.",
    )
    sms_reminders_enabled = models.BooleanField(
        default=False, help_text="Enable only after the student agrees to meal reminder SMS.",
    )

    class Meta:
        abstract = False
        verbose_name = "user"
        verbose_name_plural = "users"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(contact_number="") | models.Q(contact_number__regex=r"^[0-9]{10}$"),
                name="valid_contact_number",
            )
        ]

    @property
    def kitchen(self):
        return self.is_superuser or self.role == "kitchen"

    @property
    def display(self):
        return self.get_full_name() or self.username

    def __str__(self):
        return self.username
