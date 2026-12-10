from datetime import timedelta

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

from courses.models import CourseClass
from student.models import Notification

from .emails import send_class_approval_request_email
from .models import Registration


# signal trigger for auto notification to school admin when class met min pending students
@receiver(pre_save, sender=Registration)
def registration_old_status(sender, instance, **kwargs):
    if instance.pk:
        old_instance = Registration.objects.get(pk=instance.pk)
        instance._old_status = old_instance.status


@receiver(post_save, sender=Registration)
def registration_met_min_req_handler(sender, instance, created, **kwargs):
    old_status = getattr(instance, "_old_status", None)
    if old_status != instance.status and instance.status == "PENDING":
        course_class = (
            CourseClass.objects.select_related("course", "school")
            .filter(class_code=instance.class_code)
            .first()
        )
        if course_class and course_class.class_status == "RECRUITING":
            pending_student_count = Registration.objects.filter(
                class_code=course_class.class_code, status="PENDING"
            ).count()
            class_min_student = course_class.min_students
            if pending_student_count >= class_min_student:
                course_class.class_status = "READY_FOR_CONFIRMATION"
                course_class.save(update_fields=["class_status"])
                school_admins = course_class.school.users.filter(
                    user_type="SCHOOL_ADMIN", is_active=True
                )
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
                        school_admin.email,
                        school_admin.user_name,
                        class_label,
                        course_name,
                    )


# signal trigger for auto confirmation email to pending student
@receiver(pre_save, sender=CourseClass)
def class_old_status(sender, instance, **kwargs):
    if instance.pk:
        old_instance = CourseClass.objects.get(pk=instance.pk)
        instance.old_class_status = old_instance.class_status


@receiver(post_save, sender=CourseClass)
def class_status_become_sending_confirmation_handler(sender, instance, **kwargs):
    old_class_status = getattr(instance, "_old_class_status", None)
    if (
        old_class_status != instance.class_status
        and instance.class_status == "SENDING_CONFIRMATIONS"
    ):
        qualify_registrations = Registration.objects.filter(
            class_code=instance.class_code, status="PENDING"
        ).order_by("choice", "registration_date")[: instance.max_students]
        for registration in qualify_registrations:
            registration.status = "OFFERED"
            registration.class_offered_at = timezone.now()
            registration.offer_expires_at = timezone.now() + timedelta(days=2)
            registration.save(
                update_fields=["status", "class_offered_at", "offer_expires_at"]
            )
            Notification.objects.create(
                recipient=registration.user,
                message=(
                    f"You have received an offer for {course_name} ({class_code}). "
                    f"Please log in to your Dashboard and click Pay & Confirm before {deadline} to secure your place."
                ),
            )
