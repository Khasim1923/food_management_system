from django.db import migrations, models
from django.core.validators import MinValueValidator, MaxValueValidator

class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [
        migrations.AddField(model_name="user", name="allergies", field=models.CharField(blank=True, max_length=200, help_text="Optional; visible only to authorized kitchen staff.")),
    ]
