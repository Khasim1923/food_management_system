from django import forms

from apps.feedback.models import Feedback


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ["rating", "hygiene", "quantity", "comment"]
