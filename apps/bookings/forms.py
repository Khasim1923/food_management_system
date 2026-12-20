from django import forms


class BookingChoiceForm(forms.Form):
    # The two submit buttons in bookings/cards.html share this field name.
    choice = forms.ChoiceField(choices=[("yes", "Book"), ("no", "Skip or cancel")])
    category = forms.ChoiceField(choices=[("veg", "Veg"), ("nonveg", "Non-Veg")], required=False)


class ServeMealForm(forms.Form):
    # The service also checks ownership of the booking by this meal and serving time.
    meal = forms.IntegerField(min_value=1, max_value=99999999999)
    booking = forms.IntegerField(min_value=1, max_value=99999999999)
