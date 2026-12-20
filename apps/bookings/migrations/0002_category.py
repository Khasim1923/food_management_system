from django.db import migrations, models
from django.core.validators import MinValueValidator, MaxValueValidator

class Migration(migrations.Migration):
    dependencies = [("bookings", "0001_initial")]
    operations = [
        migrations.AddField(model_name="booking", name="category", field=models.CharField(choices=[("veg", "Veg"), ("nonveg", "Non-Veg")], default="veg", max_length=8)),
    ]
