from django.contrib import admin

from .models import Notification, Registration, Student


class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "student_no",
        "english_name",
        "chinese_name",
        "hkid_hash",
        "sex",
        "mobile",
        "employment_status",
        "salary_range",
    )
    list_select_related = ("user",)
    list_filter = ("sex", "employment_status", "salary_range")
    search_fields = (
        "student_no",
        "english_name",
        "chinese_name",
        "mobile",
        "user__email",
    )
    raw_id_fields = ("user",)


class RegistrationAdmin(admin.ModelAdmin):
    list_display = (
        "registration_no",
        "user",
        "class_code",
        "choice",
        "test_status",
        "course_fee",
        "payment_status",
        "status",
        "registration_date",
    )
    list_select_related = ("user",)
    list_filter = ("status", "payment_status", "test_status", "choice")
    search_fields = (
        "registration_no",
        "user__email",
        "class_code",
        "class_student_no",
    )
    readonly_fields = ("registration_date",)
    raw_id_fields = ("user",)
    ordering = ("-registration_date",)


class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "message", "is_read", "created_at")
    list_select_related = ("recipient",)
    list_filter = ("is_read", "created_at")
    search_fields = ("recipient__email", "message")
    raw_id_fields = ("recipient",)


admin.site.register(Student, StudentAdmin)
admin.site.register(Registration, RegistrationAdmin)
admin.site.register(Notification, NotificationAdmin)
