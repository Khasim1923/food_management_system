from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.urls import reverse
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.db import IntegrityError
from django.http import Http404
from django.shortcuts import redirect


class RuleError(Exception):
    pass


def require(ok, message):
    if not ok:
        raise RuleError(message)


def access(role):
    def decorator(view):
        @wraps(view)
        def checked(r, *args, **kwargs):
            if not r.user.is_authenticated:
                portal = {"admin": "hostel_admin_login", "kitchen": "kitchen_login"}.get(role, "student_login")
                return redirect_to_login(r.get_full_path(), reverse(portal))
            if (
                (role == "kitchen" and not r.user.kitchen)
                or (role == "student" and r.user.kitchen)
                or (role == "admin" and not (r.user.is_superuser and r.user.is_staff))
            ):
                raise PermissionDenied
            try:
                return view(r, *args, **kwargs)
            except ObjectDoesNotExist:
                raise Http404
            except RuleError as exc:
                messages.error(r, str(exc))
                return redirect(
                    r.get_full_path()
                    if r.method == "POST" and "pk" not in kwargs
                    else "home"
                )
            except IntegrityError:
                messages.error(
                    r, "This record already exists. Refresh and check your entries."
                )
                return redirect("home")

        return checked

    return decorator
