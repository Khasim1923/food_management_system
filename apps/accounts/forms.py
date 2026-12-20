from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm


class HostelLoginForm(AuthenticationForm):
    """Use Django's authentication checks for both students and staff."""

    def __init__(self, *args, portal=None, **kwargs):
        self.portal = portal
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Registration number or staff username"
        self.fields["username"].widget.attrs.update(
            {
                "autocomplete": "username",
                "autocapitalize": "none",
                "spellcheck": "false",
            }
        )

    def clean_username(self):
        value = self.cleaned_data["username"].strip()
        return value.upper() if self.portal == "student" else value

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if self.portal == "admin":
            allowed = user.is_superuser and user.is_staff
        elif self.portal == "kitchen":
            allowed = user.kitchen
        else:
            allowed = not user.kitchen
        if not allowed:
            raise forms.ValidationError("Please use the sign-in page for your role.")


class HostelPasswordForm(PasswordChangeForm):
    """Keep the current password check and Django's password validators."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Current password"


class StudentImportForm(forms.Form):
    csv = forms.FileField(
        label="Student CSV",
        widget=forms.FileInput(attrs={"accept": ".csv", "aria-label": "Student CSV"}),
    )

    def clean_csv(self):
        upload = self.cleaned_data["csv"]
        if upload.size > 500_000:
            raise forms.ValidationError("Upload a CSV of at most 500 KB.")
        return upload
