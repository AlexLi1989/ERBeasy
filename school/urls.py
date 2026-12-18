from django.urls import path

from . import views

app_name = "school"

urlpatterns = [
    path("", views.school_list, name="list"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("classes/create/", views.create_class, name="create_class"),
    path("classes/<int:class_id>/edit/", views.edit_class, name="edit_class"),
    path(
        "classes/<int:class_id>/send_confirmation/",
        views.send_confirmation,
        name="send_confirmation",
    ),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("<str:school_code>/", views.school_detail, name="detail"),
]
