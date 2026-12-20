import csv
from io import StringIO

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST

from apps.accounts.forms import HostelLoginForm, HostelPasswordForm, StudentImportForm
from apps.accounts.models import User
from apps.accounts.permissions import RuleError, access, require
from apps.accounts.services import back
from apps.bookings.consumption import admin_monthly_counts


@sensitive_post_parameters("password")
@never_cache
@require_http_methods(["GET", "POST"])
def user_login(request, portal=None):
    """Show the login form on GET and sign in on a valid POST."""
    if portal is None:
        portal = "student"
    if request.user.is_authenticated:
        if portal == "admin" and request.user.is_superuser and request.user.is_staff:
            return redirect("hostel_admin")
        if portal == "admin":
            messages.info(request, "Sign out from the current portal before using the administrator login.")
        return redirect(settings.LOGIN_REDIRECT_URL)

    if request.method == "POST":
        form = HostelLoginForm(request, data=request.POST, portal=portal)
        if form.is_valid():
            # AuthenticationForm checks the username, password and account status.
            login(request, form.get_user())

            # Return to the page that required login, if it belongs to this site.
            next_page = request.POST.get("next") or request.GET.get("next")
            if next_page and url_has_allowed_host_and_scheme(
                next_page,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_page)
            return redirect("hostel_admin" if portal == "admin" else settings.LOGIN_REDIRECT_URL)
    else:
        form = HostelLoginForm(request, portal=portal)

    form.fields["username"].widget.attrs["placeholder"] = {"student": "Y24CM133", "kitchen": "kitchen", "admin": "hosteladmin"}[portal]
    form.fields["password"].widget.attrs["placeholder"] = "Enter your password"
    return render(request, "accounts/login.html", {"form": form, "portal": portal, "next": request.GET.get("next", "")})


@never_cache
@require_POST
def user_logout(request):
    """Only the sign-out form can end a session."""
    logout(request)
    return redirect(settings.LOGOUT_REDIRECT_URL)


@sensitive_post_parameters("old_password", "new_password1", "new_password2")
@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def change_password(request):
    """Check the old password before saving the new one."""
    if request.method == "POST":
        form = HostelPasswordForm(request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            # Keep this browser signed in after the password changes.
            update_session_auth_hash(request, user)
            return redirect("home")
    else:
        form = HostelPasswordForm(request.user)

    return render(request, "accounts/password.html", {"form": form})


@require_POST
def language(r):
    r.session["te"] = not r.session.get("te", False)
    return back(r)


@access("kitchen")
def roster(r):
    from apps.accounts.services import students
    rows = students().order_by("username")
    query = r.GET.get("q", "").strip()[:150]
    if query:
        from django.db.models import Q
        rows = rows.filter(Q(username__icontains=query) | Q(first_name__icontains=query) | Q(last_name__icontains=query))
    return render(r, "accounts/roster.html", {"students": rows, "q": query})


@access("admin")
@transaction.atomic
def people(r):
    form = StudentImportForm(r.POST if r.method == "POST" else None, r.FILES)
    if r.method == "POST":
        if not form.is_valid():
            raise RuleError(str(form.errors["csv"][0]))
        f = form.cleaned_data["csv"]
        try:
            rows = list(csv.DictReader(StringIO(f.read().decode("utf-8-sig"))))
            require(0 < len(rows) <= 500, "Import 1–500 rows at a time.")
            for i, row in enumerate(rows, 2):
                u = User(
                    username=row["registration"].strip().upper(),
                    first_name=row["name"].strip(),
                    contact_number=(row.get("contact_number") or "").strip(),
                    sms_reminders_enabled=(row.get("sms_reminders_enabled") or "").strip().lower() in ("1", "true", "yes"),
                )
                u.set_password(row["password"])
                u.full_clean()
                validate_password(row["password"], u)
                u.save()
        except (
            KeyError,
            UnicodeError,
            AttributeError,
            TypeError,
            csv.Error,
            ValidationError,
        ):
            raise RuleError(
                f"Import stopped near line {locals().get('i',1)}. Check headings, duplicate IDs and passwords. No rows added."
            )
        messages.success(r, f"{len(rows)} students added.")
        return redirect("people")
    return render(
        r,
        "accounts/people.html",
        dict(users=User.objects.order_by("username"), form=form),
    )


@access("admin")
def hostel_admin(r):
    from apps.bookings.models import MealReminder
    from apps.meals.models import Meal
    from apps.bookings.models import Booking
    from django.db.models import Count
    from django.utils import timezone
    now = timezone.now()
    today = timezone.localdate(now)
    active = User.objects.filter(role="student", is_active=True, is_superuser=False)
    context = admin_monthly_counts(r.GET.get("month"), now)
    context.update(
        active_students=active.count(),
        sms_ready=active.filter(sms_reminders_enabled=True).exclude(contact_number="").count(),
    )
    context.update(
        staff_count=User.objects.filter(role="kitchen", is_active=True, is_superuser=False).count(),
        today_menu_count=Meal.objects.filter(day=today).count(),
        today_bookings=Booking.objects.filter(meal__day=today, attending=True).count(),
        reminder_statuses=MealReminder.objects.filter(meal__day=today).values("sms_status").annotate(total=Count("pk")).order_by("sms_status"),
    )
    return render(r, "accounts/hostel_admin.html", context)
