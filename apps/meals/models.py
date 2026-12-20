from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


def amount(default=0):
    return models.DecimalField(
        max_digits=11,
        decimal_places=2,
        default=default,
        validators=[MinValueValidator(0)],
    )


KINDS = [(1, "Breakfast"), (2, "Lunch"), (3, "Dinner")]


class Schedule(models.Model):
    kind = models.PositiveSmallIntegerField(choices=KINDS, primary_key=True)
    previous_day = models.BooleanField(default=False)
    book_start = models.TimeField()
    book_end = models.TimeField()
    serve_start = models.TimeField()
    serve_end = models.TimeField()
    feedback_start = models.TimeField()
    feedback_end = models.TimeField()

    @property
    def booking_cutoff(self):
        # This property is displayed in the admin and used to sync legacy columns.
        if self.serve_start is None:
            return None
        return (datetime.combine(datetime.today().date(), self.serve_start) - timedelta(hours=2)).time()

    def clean(self):
        for key in ("serve", "feedback"):
            a, b = getattr(self, key + "_start"), getattr(self, key + "_end")
            if a and b and a >= b:
                raise ValidationError(
                    {key + "_end": "Start must be earlier than end within each window."}
                )
        if self.serve_start is not None and self.serve_start < time(2, 30):
            raise ValidationError({"serve_start": "Serving must start at or after 2:30 AM to allow same-day booking and a reminder."})

    def save(self, *args, **kwargs):
        self.previous_day = False
        self.book_start = time.min
        self.book_end = self.booking_cutoff
        super().save(*args, **kwargs)

    def __str__(self):
        return self.get_kind_display()


class Meal(models.Model):
    day = models.DateField(db_index=True)
    slot = models.ForeignKey(Schedule, on_delete=models.PROTECT)
    name = models.CharField(max_length=90)
    sides = models.CharField(max_length=160, blank=True)
    cost = amount()
    chef_note = models.CharField(max_length=180, blank=True)
    nonveg_name = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["day", "slot_id"]
        constraints = [
            models.UniqueConstraint(fields=["day", "slot"], name="meal_once")
        ]

    @property
    def kind(self):
        return self.slot.get_kind_display()

    def window(self, key):
        if key == "book":
            start = timezone.make_aware(datetime.combine(self.day, time.min))
            serve_start = timezone.make_aware(datetime.combine(self.day, self.slot.serve_start))
            return start, serve_start - timedelta(hours=2)
        return tuple(
            timezone.make_aware(datetime.combine(self.day, getattr(self.slot, key + "_" + p)))
            for p in ("start", "end")
        )

    def opened(self, key, at=None):
        at = at or timezone.now()
        if hasattr(self, "waste") and key != "feedback":
            return False
        start, end = self.window(key)
        # Never permit an early, late or future-day booking, even in demo mode.
        if key == "book":
            return start <= at < end
        if settings.DEMO_MODE:
            return self.day == timezone.localdate(at)
        return start <= at < end

    def __str__(self):
        return f"{self.day} {self.kind} • {self.name}"
