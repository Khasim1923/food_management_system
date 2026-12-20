from django.contrib import admin
from django.urls import include, path
from apps.meals import views as meal_views
from apps.feedback import views as feedback_views

# Each app owns its paths. Keep the existing public URLs and template names.
urlpatterns = [
    path("admin/mess/", include("config.legacy_urls")),
    path("admin/", admin.site.urls),
    path("", include("apps.accounts.urls")),
    path("menu/", include("apps.meals.urls")),
    path("food/", meal_views.menus, name="food"),
    path("food_survey/", feedback_views.reviews, name="food_survey"),
    path("", include("apps.bookings.urls")),
    path("", include("apps.feedback.urls")),
    path("", include("apps.inventory.urls")),
    path("", include("apps.dashboard.urls")),
]
