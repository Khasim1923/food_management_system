from django.db import migrations, models
from django.core.validators import MinValueValidator, MaxValueValidator

class Migration(migrations.Migration):
    dependencies = [("meals", "0002_schedule")]
    operations = [
        migrations.AddField(model_name="meal", name="nonveg_name", field=models.CharField(blank=True, max_length=120)),
        migrations.AddField(model_name="meal", name="chef_note", field=models.CharField(blank=True, max_length=180)),
    ]
