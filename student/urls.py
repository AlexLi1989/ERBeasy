from django.urls import path

from . import views

app_name = "student"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path(
        "registrations/<int:registration_id>/drop/",
        views.drop_registration,
        name="drop_registration",
    ),
    path(
        "registrations/<int:registration_id>/decline/",
        views.decline_offer,
        name="decline_offer",
    ),
    path(
        "registrations/<int:registration_id>/confirm_free/",
        views.confirm_offer_no_payment,
        name="confirm_offer_no_payment",
    ),
    path(
        "registrations/<int:registration_id>/confirm_pay/",
        views.confirm_offer_with_payment,
        name="confirm_offer_with_payment",
    ),
    path("dashboard/edit_profile/", views.edit_profile, name="edit_profile"),
    path("apply/", views.apply_select, name="apply_select"),
    path(
        "apply/_second_choice_options/",
        views._second_choice_options,
        name="_second_choice_options",
    ),
    path("apply/confirm/", views.apply_confirm, name="apply_confirm"),
    path(
        "classes/<int:class_id>/toggle_save/",
        views.toggle_save_class,
        name="toggle_save_class",
    ),
    path(
        "notifications/<int:notification_id>/delete/",
        views.delete_notification,
        name="delete_notification",
    ),
    path(
        "notifications/clear/",
        views.clear_notifications,
        name="clear_notifications",
    ),
]
