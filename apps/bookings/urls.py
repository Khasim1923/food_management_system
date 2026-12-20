from django.urls import path

from . import views

urlpatterns = [
    path("meal/<int:pk>/choice/", views.book, name="book"),
    path("bookings/", views.history, name="history"),
    path("consumption/", views.consumption, name="consumption"),
    path("serve/", views.serve, name="serve"),
]
