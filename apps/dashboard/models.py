from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.meals.models import amount


class Waste(models.Model):
    meal = models.OneToOneField(
        "meals.Meal", on_delete=models.PROTECT, related_name="waste"
    )
    prepared = amount()
    served = amount()
    reusable = amount()
    plate = amount()
    staff = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    # An optional record of safely assessed surplus, not an automatic donation authorization.
    surplus_people = models.PositiveIntegerField(default=0)
    donated_people = models.PositiveIntegerField(default=0)
    ngo_name = models.CharField(max_length=120, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.donated_people > self.surplus_people:
            raise ValidationError("Donated portions cannot exceed the recorded safe surplus portions.")
        if self.donated_people and not self.ngo_name.strip():
            raise ValidationError("Record the recipient organization for a completed donation.")
        if None in [self.prepared, self.served, self.reusable, self.plate]:
            return
        if (
            self.prepared <= 0
            or self.served + self.reusable > self.prepared
            or self.plate > self.served
        ):
            raise ValidationError(
                "Check weights. Served + reusable cannot exceed prepared. Plate waste cannot exceed served."
            )

    @property
    def leftover(self):
        return self.prepared - self.served

    @property
    def discarded(self):
        return self.leftover - self.reusable + self.plate

    @property
    def percent(self):
        return round(100 * self.discarded / self.prepared, 1) if self.prepared else 0
