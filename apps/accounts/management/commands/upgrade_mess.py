"""Optional one-time upgrade for the original two-migration PostgreSQL schema."""

from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.migrations.recorder import MigrationRecorder

from config.legacy_urls import MODEL_APPS


class Command(BaseCommand):
    help = "Validate an original single-app database. Add --apply to rename tables in place."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Perform the upgrade")

    @transaction.atomic
    def handle(self, *args, **options):
        recorder = MigrationRecorder(connection)
        history = set(recorder.applied_migrations())
        original = {("mess", "0001_initial"), ("mess", "0002_schedule")}
        labels = set(MODEL_APPS.values())
        initial = {(app, "0001_initial") for app in labels} | {
            ("meals", "0002_schedule")
        }
        if initial <= history:
            self.stdout.write("The six apps are already installed. No changes made.")
            return
        if {row for row in history if row[0] == "mess"} != original or any(
            app in labels for app, _ in history
        ):
            raise CommandError(
                "Expected the original completed mess database only. No changes made."
            )

        # The models and their column names have not changed. Include both user M2M tables.
        tables = {
            f"mess_{name}": apps.get_model(label, name)
            for name, label in MODEL_APPS.items()
        }
        user = tables["mess_user"]
        for field in user._meta.local_many_to_many:
            tables["mess_user_" + field.name] = field.remote_field.through
        existing = set(connection.introspection.table_names())
        if {t for t in existing if t.startswith("mess_")} != set(tables):
            raise CommandError("Missing or unexpected legacy tables. No changes made.")
        if ContentType.objects.filter(app_label__in=labels).exists():
            raise CommandError("Target content types already exist. No changes made.")

        with connection.cursor() as cursor:
            for old, model in tables.items():
                columns = {
                    f.name
                    for f in connection.introspection.get_table_description(cursor, old)
                }
                expected = {f.column for f in model._meta.local_fields}
                if columns != expected or model._meta.db_table in existing:
                    raise CommandError(f"Schema mismatch for {old}. No changes made.")
            if not options["apply"]:
                self.stdout.write(
                    f"Validated {len(tables)} old tables. No data changed. Use --apply to upgrade."
                )
                return

            # PostgreSQL keeps row IDs and foreign keys intact across table renames.
            quote = connection.ops.quote_name
            for old, model in tables.items():
                cursor.execute(
                    f"ALTER TABLE {quote(old)} RENAME TO {quote(model._meta.db_table)}"
                )

        # Preserve content-type primary keys, group permissions and admin log references.
        for name, label in MODEL_APPS.items():
            ContentType.objects.filter(app_label="mess", model=name).update(
                app_label=label
            )
        # These exact initial migrations describe the tables just adopted. Leave
        # the old history for audit. Later schema changes use normal migrations.
        for app, migration in sorted(initial):
            recorder.record_applied(app, migration)
        ContentType.objects.clear_cache()
        self.stdout.write(
            self.style.SUCCESS("Upgrade complete. Run python manage.py migrate.")
        )
