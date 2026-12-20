from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Feedback(models.Model):
    attendance = models.OneToOneField(
        "bookings.Attendance", on_delete=models.PROTECT, related_name="feedback"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    hygiene = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], default=3)
    quantity = models.CharField(
        max_length=6, choices=[(q, q) for q in ("Less", "Enough", "Excess")]
    )
    comment = models.CharField(max_length=300, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    @property
    def sentiment(self):
        # A transparent rating-based heuristic; not a trained NLP classifier.
        return "Positive" if self.rating >= 4 else "Negative" if self.rating <= 2 else "Neutral"
