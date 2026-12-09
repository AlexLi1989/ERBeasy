from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from student.models import Notification

from .emails import send_class_approval_request_email
from .models import Registration


@receiver(pre_save, sender=Registration)
def registration_old_status(sender, instance, **kwargs):
    if instance.pk:
        old_instance = Registration.objects.get(pk=instance.pk)
        instance._old_status = old_instance.status


@receiver(post_save, sender=Registration)
def registration_met_min_req_handler(sender, instance, created, **kwargs):
    old_status = getattr(instance, "_old_status", None)
    if (
        old_status != instance.status
        and instance.status == "PENDING"
        and instance.course_class.class_status == "RECRUITING"
    ):
        pending_student_count = Registration.objects.filter(
            course_class_id=f"{instance.course_class_id}", status="PENDING"
        ).count()
        class_min_student = instance.course_class.min_students
        if pending_student_count >= class_min_student:
            instance.course_class.class_status = "READY_FOR_CONFIRMATION"
            instance.course_class.save(update_fields=["class_status"])
            school_admins = instance.course_class.school.users.filter(
                user_type="SCHOOL_ADMIN", is_active=True
            )
            course_class = instance.course_class
            course_name = course_class.course.course_name
            course_class_name = course_class.class_name
            course_class_code = course_class.class_code
            class_label = (
                f"{course_class_name} {course_class_code}"
                if course_class_code
                else course_class_name
            )

            for school_admin in school_admins:
                Notification.objects.create(
                    recipient=school_admin,
                    message=f"New class 「'{class_label}' ({course_name})」 requires your approval."[
                        :255
                    ],
                )
                send_class_approval_request_email(
                    school_admin.email, school_admin.user_name, class_label, course_name
                )
