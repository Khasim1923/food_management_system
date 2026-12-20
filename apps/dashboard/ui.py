from datetime import datetime, time, timedelta
from django.conf import settings
from django.utils import timezone
from apps.meals.models import Meal


def context(request):
    user = request.user
    te = request.session.get("te", False)
    nav = [
        ("home", "layout-dashboard", "Overview", "హోమ్"),
        ("menus", "calendar-days", "Weekly menu", "వారపు మెనూ"),
        ("history", "rotate-ccw-clock", "My bookings", "నా బుకింగ్స్"),
        ("reviews", "message-square-heart", "Feedback", "అభిప్రాయం"),
    ]
    if user.is_authenticated and user.kitchen:
        nav = [
            ("home", "layout-dashboard", "Kitchen", "వంటగది"),
            ("menus", "calendar-days", "Manage menu", "మెనూ"),
            ("serve", "hand-platter", "Serve meals", "భోజనం వడ్డించండి"),
            ("plan", "cooking-pot", "Plan cooking", "వంట ప్రణాళిక"),
            ("stock", "package", "Stock", "సరుకులు"),
            ("waste", "scale", "Record waste", "వ్యర్థాలు"),
            ("reports", "chart-no-axes-combined", "Reports", "నివేదికలు"),
            ("reviews", "message-square-heart", "Feedback", "అభిప్రాయం"),
        ]
        if user.is_superuser:
            nav += [
                ("people", "users", "People", "సభ్యులు"),
                ("admin:index", "settings", "Administration", "నిర్వహణ"),
            ]
    now = timezone.now()
    today = timezone.localdate(now)
    # The portal link remains useful for menus; the Pre-Book label appears only while a meal is bookable.
    open_meals = [m for m in Meal.objects.filter(day=today).select_related("slot", "waste") if m.opened("book", now)]
    return {
        "booking_open_today": bool(open_meals),
        "booking_last_deadline": max((m.window("book")[1] for m in open_meals), default=None),
        "day_rollover": timezone.make_aware(datetime.combine(today + timedelta(days=1), time.min)),
        "te": te,
        "demo": settings.DEMO_MODE,
        "today": today,
        "nav": [(key, icon, t if te else en) for key, icon, en, t in nav],
        "active": request.resolver_match.url_name if request.resolver_match else "",
    }
