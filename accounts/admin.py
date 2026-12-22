from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = (
        "date_joined",
        "email",
        "user_name",
        "user_type",
        "school",
        "is_active",
        "is_staff",
    )
    list_select_related = ("school",)
    list_filter = ("user_type", "is_active", "is_staff", "must_change_password")
    search_fields = ("email", "user_name", "contact_no")
    filter_horizontal = ("groups", "user_permissions", "saved_classes")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "User Profile",
            {
                "fields": (
                    "user_type",
                    "user_name",
                    "user_post",
                    "contact_no",
                    "school",
                    "saved_classes",
                )
            },
        ),
        (
            "Status",
            {
                "fields": ("must_change_password",),
            },
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        ("Important Dates", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "password1",
                    "password2",
                    "user_type",
                    "user_name",
                    "user_post",
                    "contact_no",
                    "school",
                    "must_change_password",
                    "is_staff",
                    "is_active",
                ),
            },
        ),
    )
    readonly_fields = ("last_login", "date_joined")
