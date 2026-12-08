from django.contrib import admin

from .models import School


class SchoolAdmin(admin.ModelAdmin):
    list_display = (
        "school_code",
        "school_name",
        "phone_no",
        "school_address",
        "is_active",
    )
    list_filter = ("is_active",)
    search_fields = ("school_code", "school_name", "phone_no", "school_address")
    ordering = ("school_code",)


admin.site.register(School, SchoolAdmin)
