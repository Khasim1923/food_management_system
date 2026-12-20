from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.permissions import access, require
from apps.accounts.services import say
from apps.feedback.forms import FeedbackForm
from apps.feedback.models import Feedback
from apps.feedback.services import review
from apps.meals.services import cards


@login_required
def reviews(r):
    rows = Feedback.objects.select_related("attendance__booking__meal__slot").order_by(
        "-created"
    )
    pending = []
    if not r.user.kitchen:
        rows = rows.filter(attendance__booking__student=r.user)
        today = timezone.localdate()
        pending = [
            m
            for m in cards(r.user, today, today)
            if m.eaten and not hasattr(m.choice.attendance, "feedback")
        ]
    stats = rows.aggregate(avg=Avg("rating"), hygiene_avg=Avg("hygiene"), total=Count("pk"))
    quantities = rows.order_by().values("quantity").annotate(n=Count("pk"))
    return render(
        r,
        "feedback/reviews.html",
        dict(rows=rows, pending=pending, quantities=quantities, **stats),
    )


@access("student")
@require_POST
def rate(r, pk):
    form = FeedbackForm(r.POST)
    require(form.is_valid(), "Select 1–5 stars and a portion size.")
    review(r.user, pk, form)
    messages.success(
        r, say(r, "Thanks for your feedback!", "మీ అభిప్రాయానికి ధన్యవాదాలు!")
    )
    return redirect("reviews")
