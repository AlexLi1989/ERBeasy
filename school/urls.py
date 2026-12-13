from django.urls import path

from . import views

app_name = "school"

urlpatterns = [
    path("", views.school_list, name="list"),
    path("<str:school_code>/", views.school_detail, name="detail"),
    # path("dashboard/", views.dashboard, name="dashboard"),
]
