"""Use a separate terminal or deployment worker, e.g. --watch."""
import time
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections, OperationalError, InterfaceError
from django.utils import timezone

from apps.bookings.reminders import delivery_mode, due_meals, pending_students, run_once


class Command(BaseCommand):
    help = "Send due meal reminders once, watch continuously, or preview without writing/sending."

    def add_arguments(self, parser):
        parser.add_argument("--watch", action="store_true", help="Poll every 30 seconds until stopped.")
        parser.add_argument("--preview", action="store_true", help="Read-only; never sends SMS or creates records.")
        parser.add_argument("--at", help="Preview local date/time as YYYY-MM-DD HH:MM (only with --preview).")

    def handle(self, *args, **options):
        if options["at"] and not options["preview"]:
            raise CommandError("--at is allowed only with --preview.")
        if options["preview"] and options["watch"]:
            raise CommandError("Use preview or watch, not both.")
        if options["preview"]:
            at = timezone.now()
            if options["at"]:
                try:
                    at = timezone.make_aware(datetime.strptime(options["at"], "%Y-%m-%d %H:%M"))
                except ValueError:
                    raise CommandError("Use YYYY-MM-DD HH:MM in local India time.")
            meals = list(due_meals(at))
            for meal in meals:
                users = pending_students(meal)
                self.stdout.write(f"{meal.day} {meal.kind}: {users.count()} undecided students, "
                                  f"{users.filter(sms_reminders_enabled=True).exclude(contact_number='').count()} SMS-enabled contacts.")
            if not meals:
                self.stdout.write("No meal is in its 30-minute reminder window at that time.")
            self.stdout.write("Preview only — no records created or SMS sent.")
            return
        try:
            mode = delivery_mode()
        except ValueError as exc:
            raise CommandError(str(exc))
        self.stdout.write(f"Reminder worker: {mode}. Ctrl+C stops watch mode.")
        while True:
            close_old_connections()
            try:
                stats = run_once(write=self.stdout.write)
            except (OperationalError, InterfaceError):
                if not options["watch"]:
                    raise CommandError("Database connection failed; check Neon connectivity.")
                self.stderr.write("Database temporarily unavailable. Will check again in 30 seconds.")
            else:
                if stats["created"] or not options["watch"]:
                    self.stdout.write(str(stats))
            if not options["watch"]:
                break
            try:
                time.sleep(30)
            except KeyboardInterrupt:
                self.stdout.write("Reminder worker stopped.")
                break
