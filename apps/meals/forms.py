from django import forms

from apps.meals.models import Meal


class MenuForm(forms.ModelForm):
    class Meta:
        model = Meal
        fields = ["name", "sides", "cost", "chef_note", "nonveg_name"]
        labels = {
            "name": "Main dish",
            "sides": "Also served",
            "cost": "Estimated cost per serving (₹)",
        }
