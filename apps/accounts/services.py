from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

from apps.accounts.models import User


def students():
    return User.objects.filter(role="student", is_superuser=False, is_active=True)


def say(r, en, te):
    return te if r.session.get("te") else en


def back(r):
    target = r.POST.get("next")
    if target and url_has_allowed_host_and_scheme(
        target, {r.get_host()}, require_https=r.is_secure()
    ):
        return redirect(target)
    # Quick booking has no next field. Keep the student on the dashboard.
    return redirect("home" if r.user.is_authenticated else "landing")
