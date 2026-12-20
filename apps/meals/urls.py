from django.urls import path

from . import views

urlpatterns = [
    path("", views.menus, name="menus"),
    path("<int:slot>/", views.edit, name="edit"),
]
