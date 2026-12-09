from django.contrib import admin, messages

from .models import Course, CourseClass


class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "course_code",
        "course_name",
        "category",
        "course_type",
        "study_mode",
        "no_of_hours",
        "course_fee",
        "course_subsidize_fee",
        "test_needed",
        "course_effective_date",
        "course_expiry_date",
    )
    list_filter = ("category", "course_type", "study_mode", "test_needed")
    search_fields = ("course_code", "course_name", "category", "course_type")
    ordering = ("course_code",)


class CourseClassAdmin(admin.ModelAdmin):
    list_display = (
        "class_code",
        "class_name",
        "course",
        "school",
        "teacher",
        "min_students",
        "max_students",
        "class_start_date",
        "reg_expiry_date",
        "class_status",
    )
    list_select_related = ("course", "school")
    list_filter = ("class_status", "school", "course__category", "class_start_date")
    search_fields = (
        "class_code",
        "class_name",
        "teacher",
        "venue",
        "course__course_code",
        "school__school_code",
    )
    ordering = ("-class_start_date", "class_code")
    actions = ["approve_classes", "approve_sending_confirmations"]

    def _generate_class_code(self, course_class):
        prefix = f"{course_class.school.school_code}{course_class.course.course_code}"[
            :9
        ].upper()
        seq = 1
        while True:
            candidate = f"{prefix}{seq:03d}"[:12]
            if not CourseClass.objects.filter(class_code=candidate).exists():
                return candidate
            seq += 1

    @admin.action(
        description="Approve selected classes (Generate class_code & Recruiting)"
    )
    def approve_classes(self, request, queryset):
        pending_qs = queryset.filter(
            class_status=CourseClass.ClassStatus.PENDING_APPROVAL
        )
        updated_count = 0

        for obj in pending_qs:
            if not obj.class_code:
                obj.class_code = self._generate_class_code(obj)
            obj.class_status = CourseClass.ClassStatus.RECRUITING
            obj.save(update_fields=["class_code", "class_status"])
            updated_count += 1

        self.message_user(
            request,
            f"Successfully approved {updated_count} class(es) for recruiting.",
            level=messages.SUCCESS,
        )

    @admin.action(description="Approve sending confirmations (Ready -> Sending)")
    def approve_sending_confirmations(self, request, queryset):
        ready_qs = queryset.filter(
            class_status=CourseClass.ClassStatus.READY_FOR_CONFIRMATION
        )
        updated_count = 0

        for obj in ready_qs:
            obj.class_status = CourseClass.ClassStatus.SENDING_CONFIRMATIONS
            obj.save(update_fields=["class_status"])
            updated_count += 1

        self.message_user(
            request,
            f"Triggered confirmation sending for {updated_count} class(es).",
            level=messages.SUCCESS,
        )


admin.site.register(Course, CourseAdmin)
admin.site.register(CourseClass, CourseClassAdmin)
