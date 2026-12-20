from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.meals.models import amount


class Ingredient(models.Model):
    name = models.CharField(max_length=60, unique=True)
    unit = models.CharField(
        max_length=4, choices=[("kg", "kg"), ("L", "L"), ("pcs", "pcs")]
    )
    stock = models.DecimalField(
        max_digits=12, decimal_places=3, default=0, editable=False
    )
    minimum = amount()
    price = amount()
    expiry = models.DateField(
        null=True, blank=True, help_text="Earliest expiry in stock"
    )

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(stock__gte=0), name="nonnegative_stock"
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.unit})"


class Portion(models.Model):
    meal = models.ForeignKey(
        "meals.Meal", on_delete=models.PROTECT, related_name="portions"
    )
    item = models.ForeignKey(Ingredient, on_delete=models.PROTECT)
    per_person = models.DecimalField(
        max_digits=8,
        decimal_places=3,
        validators=[MinValueValidator(0.001)],
        help_text="Use kg, L or pieces per person. 150 g = 0.150 kg.",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["meal", "item"], name="one_portion")
        ]


class Movement(models.Model):
    item = models.ForeignKey(Ingredient, on_delete=models.PROTECT)
    delta = models.DecimalField(max_digits=12, decimal_places=3)
    staff = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    meal = models.ForeignKey("meals.Meal", on_delete=models.PROTECT, null=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["item", "meal"], name="one_deduction")
        ]


class Prediction(models.Model):
    meal = models.ForeignKey("meals.Meal", on_delete=models.PROTECT)
    bookings = models.PositiveIntegerField()
    expected = models.PositiveIntegerField()
    planned = models.PositiveIntegerField()
    method = models.CharField(max_length=100)
    created = models.DateTimeField(auto_now_add=True)
