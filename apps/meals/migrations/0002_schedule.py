from django.db import migrations


def setup(apps, schema_editor):
    Schedule = apps.get_model("meals", "Schedule")
    for k, a, b, c, d, e, f in [
        (1, 21, 22, 7, 10, 8, 10),
        (2, 9, 10, 12, 14, 12, 14),
        (3, 14, 15, 19, 21, 19, 21),
    ]:
        Schedule.objects.create(
            kind=k,
            previous_day=k == 1,
            book_start=f"{a}:00",
            book_end=f"{b}:00",
            serve_start=f"{c}:00",
            serve_end=f"{d}:00",
            feedback_start=f"{e}:00",
            feedback_end=f"{f}:00",
        )


class Migration(migrations.Migration):
    dependencies = [("meals", "0001_initial")]
    operations = [migrations.RunPython(setup, migrations.RunPython.noop)]
