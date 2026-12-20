from django.urls import path

from . import views

urlpatterns = [
    path("feedback/", views.reviews, name="reviews"),
    path("meal/<int:pk>/rate/", views.rate, name="rate"),
]
