from django.db import migrations, models
from django.core.validators import RegexValidator


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_allergies")]
    operations = [
        migrations.AddField(
            model_name="user", name="contact_number",
            field=models.CharField(blank=True, max_length=10,
                validators=[RegexValidator(r"\A[0-9]{10}\Z", "Enter exactly 10 digits, without a country code.")],
                help_text="Enter 10 digits only, without +91, spaces or dashes."),
        ),
        migrations.AddField(
            model_name="user", name="sms_reminders_enabled",
            field=models.BooleanField(default=False, help_text="Enable only after the student agrees to meal reminder SMS."),
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.CheckConstraint(condition=models.Q(contact_number="") | models.Q(contact_number__regex=r"^[0-9]{10}$"), name="valid_contact_number"),
        ),
    ]
