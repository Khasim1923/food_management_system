"""Keep old admin bookmarks usable after the app split."""

from django.http import Http404
from django.shortcuts import redirect
from django.urls import path

MODEL_APPS = {
    "user": "accounts",
    "meal": "meals",
    "schedule": "meals",
    "booking": "bookings",
    "attendance": "bookings",
    "feedback": "feedback",
    "ingredient": "inventory",
    "portion": "inventory",
    "prediction": "inventory",
    "movement": "inventory",
    "waste": "dashboard",
}


def old_admin(request, model=None, rest=""):
    if not model:
        return redirect("admin:index")
    if model not in MODEL_APPS:
        raise Http404
    target = f"/admin/{MODEL_APPS[model]}/{model}/{rest}"
    if request.GET:
        target += "?" + request.GET.urlencode()
    return redirect(target, preserve_request=True)


urlpatterns = [
    path("", old_admin),
    path("<str:model>/", old_admin),
    path("<str:model>/<path:rest>", old_admin),
]
