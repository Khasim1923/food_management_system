from django import forms

from apps.inventory.models import Ingredient, Portion


class ItemForm(forms.ModelForm):
    class Meta:
        model = Ingredient
        fields = ["name", "unit", "price", "minimum", "expiry"]
        labels = {"minimum": "Alert below", "price": "Price per unit (₹)"}
        widgets = {"expiry": forms.DateInput(attrs={"type": "date"})}


class PortionForm(forms.ModelForm):
    class Meta:
        model = Portion
        fields = ["item", "per_person"]
