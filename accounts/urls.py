from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("login/", views.login, name="login"),
    path("password_reset/", views.password_reset, name="password_reset"),
    path("logout/", views.logout, name="logout"),
    path("register/", views.register, name="register"),
]
