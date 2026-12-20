from django import forms

from apps.dashboard.models import Waste


class SurplusForm(forms.ModelForm):
    class Meta:
        model = Waste
        fields = ["surplus_people", "donated_people", "ngo_name"]


class WasteForm(forms.ModelForm):
    class Meta:
        model = Waste
        fields = ["prepared", "served", "reusable", "plate", "surplus_people", "donated_people", "ngo_name"]
        labels = {
            "prepared": "Total cooked (kg)",
            "served": "Served to students (kg)",
            "reusable": "Unserved and kept for reuse (kg)",
            "plate": "Left on plates (kg)",
            "surplus_people": "Safe surplus portions (staff assessed)",
            "donated_people": "Portions actually distributed",
            "ngo_name": "Recipient NGO / organization",
        }
