from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("bookings", "0002_category"), ("accounts", "0003_contact_number"), ("meals", "0004_daily_booking_windows")]
    operations = [
        migrations.CreateModel(
            name="MealReminder",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="meal_reminders", to=settings.AUTH_USER_MODEL)),
                ("meal", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="reminders", to="meals.meal")),
                ("deadline", models.DateTimeField()),
                ("created", models.DateTimeField(auto_now_add=True)),
                ("sms_status", models.CharField(choices=[
                    ("in_app", "In-app only"), ("no_contact", "No valid contact / SMS disabled"),
                    ("logged", "Local demo – not sent"), ("sending", "Sending / outcome unknown"),
                    ("accepted", "Accepted by SMS gateway"), ("failed", "Gateway rejected"),
                    ("unknown", "Unknown gateway outcome")], default="in_app", max_length=16)),
                ("provider_request_id", models.CharField(blank=True, max_length=120)),
                ("sent_at", models.DateTimeField(blank=True, null=True)),
            ],
            options={"ordering": ["-created"], "constraints": [models.UniqueConstraint(fields=("student","meal"), name="one_meal_reminder")]},
        ),
    ]
