from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.user_login, name="login"),
    path("student_login/", views.user_login, {"portal": "student"}, name="student_login"),
    path("admin_login/", views.user_login, {"portal": "kitchen"}, name="legacy_kitchen_login"),
    path("kitchen_login/", views.user_login, {"portal": "kitchen"}, name="kitchen_login"),
    path("hostel-admin/login/", views.user_login, {"portal": "admin"}, name="hostel_admin_login"),
    path("hostel-admin/", views.hostel_admin, name="hostel_admin"),
    path("logout/", views.user_logout, name="logout"),
    path("password/", views.change_password, name="password"),
    path("language/", views.language, name="language"),
    path("people/", views.people, name="people"),
    path("roster/", views.roster, name="roster"),
]
