from django.urls import path

from . import views

app_name = "courses"

urlpatterns = [
    path("", views.course_list, name="list"),
    path("class/<int:pk>/", views.class_detail, name="class_detail"),
    path(
        "class/<int:class_id>/apply/",
        views.class_detail_apply,
        name="class_detail_apply",
    ),
    path(
        "test_hub/",
        views.test_hub,
        name="test_hub",
    ),
    path(
        "test/<int:registration_id>/",
        views.take_test,
        name="take_test",
    ),
    path("<str:course_code>/", views.course_detail, name="detail"),
]
