from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = (
        "email",
        "user_name",
        "user_type",
        "school",
        "is_active",
        "is_staff",
    )
    list_filter = ("user_type", "is_active", "is_staff", "must_change_password")
    search_fields = ("email", "user_name", "contact_no")
    filter_horizontal = ("saved_classes",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "User Profile",
            {
                "fields": (
                    "user_type",
                    "user_name",
                    "user_post",
                    "user_rank",
                    "contact_no",
                    "school",
                    "saved_classes",
                )
            },
        ),
        (
            "Status & Validity",
            {
                "fields": (
                    "must_change_password",
                    "effective_date",
                    "expiry_date",
                )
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
                    "user_rank",
                    "contact_no",
                    "school",
                    "must_change_password",
                    "effective_date",
                    "expiry_date",
                    "is_staff",
                    "is_active",
                ),
            },
        ),
    )
    readonly_fields = ("last_login", "date_joined")
