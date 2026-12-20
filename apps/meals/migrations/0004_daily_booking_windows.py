from datetime import datetime, time, timedelta
from django.db import migrations


def sync_booking_windows(apps, schema_editor):
    Schedule = apps.get_model("meals", "Schedule")
    for schedule in Schedule.objects.all():
        cutoff = (datetime.combine(datetime(2000, 1, 1).date(), schedule.serve_start) - timedelta(hours=2)).time()
        Schedule.objects.filter(pk=schedule.pk).update(previous_day=False, book_start=time.min, book_end=cutoff)


class Migration(migrations.Migration):
    dependencies = [("meals", "0003_chef_note")]
    operations = [migrations.RunPython(sync_booking_windows, migrations.RunPython.noop)]
