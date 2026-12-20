from django.urls import path

from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("dashboard/", views.home, name="home"),
    path("waste/", views.waste, name="waste"),
    path("reports/", views.reports, name="reports"),
    path("prep/", views.prep_overview, name="prep"),
    path("export/<str:kind>/", views.export_data, name="export_data"),
]
