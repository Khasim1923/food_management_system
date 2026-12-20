from django.db import migrations, models
from django.core.validators import MinValueValidator, MaxValueValidator

class Migration(migrations.Migration):
    dependencies = [("dashboard", "0001_initial")]
    operations = [
        migrations.AddField(model_name="waste", name="surplus_people", field=models.PositiveIntegerField(default=0)),
        migrations.AddField(model_name="waste", name="donated_people", field=models.PositiveIntegerField(default=0)),
        migrations.AddField(model_name="waste", name="ngo_name", field=models.CharField(max_length=120, blank=True)),
    ]
