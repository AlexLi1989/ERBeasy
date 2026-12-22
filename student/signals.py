from datetime import datetime, timedelta

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

from courses.models import CourseClass
from student.models import Notification

from .emails import (
    send_class_approval_request_email,
    send_class_approved_by_erb_email,
    send_class_full_registration_auto_drop_email,
    send_student_confirmation_email,
)
from .models import Registration


# issue offer helper
def _issue_offer(registration, course_class):
    now = timezone.now()
    default_expires_at = now + timedelta(days=2)
    if course_class.class_start_date:
        class_start_naive = datetime.combine(
            course_class.class_start_date, datetime.min.time()
        )
        class_start_deadline = timezone.make_aware(class_start_naive)
        expires_at = min(default_expires_at, class_start_deadline)
    else:
        expires_at = default_expires_at
    registration.status = "OFFERED"
    registration.class_offered_at = now
    registration.offer_expires_at = expires_at
    registration.save(update_fields=["status", "class_offered_at", "offer_expires_at"])
    deadline_str = timezone.localtime(expires_at).strftime("%d %b %Y, %I:%M %p")
    course_name = course_class.course.course_name
    class_name = course_class.class_name
    Notification.objects.create(
        recipient=registration.user,
        message=(
            f"You have received an offer for {course_name} ({class_name}). "
            f"Please log in to your Dashboard and click Pay & Confirm before {deadline_str} to secure your place."
        ),
    )
    send_student_confirmation_email(
        registration.user.email,
        registration.user.user_name,
        course_name,
        class_name,
        deadline_str,
    )


# signal trigger for auto notification when pending class approved by erb admin
@receiver(pre_save, sender=CourseClass)
def course_class_old_status(sender, instance, **kwargs):
    if instance.pk:
        old_instance = CourseClass.objects.get(pk=instance.pk)
        instance._old_status = old_instance.class_status


@receiver(post_save, sender=CourseClass)
def course_class_approved_by_erb_admin(sender, instance, **kwargs):
    old_status = getattr(instance, "_old_status", None)
    if (
        old_status != instance.class_status
        and old_status == "PENDING_APPROVAL"
        and instance.class_status == "RECRUITING"
    ):
        course_class = CourseClass.objects.select_related("course", "school").get(
            pk=instance.pk
        )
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
                message=f"Your class 「'{class_label}' ({course_name})」 has been approved by ERB and is now recruiting.",
            )
            send_class_approved_by_erb_email(
                school_admin.email,
                school_admin.user_name,
                class_label,
                course_name,
            )


# signal trigger for auto notification to school admin when class met min pending students, or auto offering to new pending student if already recruiting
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
                        message=f"New class 「'{class_label}' ({course_name})」 requires your approval.",
                    )
                    send_class_approval_request_email(
                        school_admin.email,
                        school_admin.user_name,
                        class_label,
                        course_name,
                    )
        elif course_class and course_class.class_status in [
            "SENDING_CONFIRMATIONS",
            "OPEN_AVAILABLE",
        ]:
            occupied_count = Registration.objects.filter(
                class_code=course_class.class_code, status__in=["ACCEPTED", "OFFERED"]
            ).count()
            class_max_student = course_class.max_students
            if occupied_count < class_max_student:
                next_in_line = (
                    Registration.objects.filter(
                        class_code=instance.class_code, status="PENDING"
                    )
                    .select_related("user")
                    .order_by("choice", "registration_date")
                    .first()
                )
                if next_in_line:
                    _issue_offer(next_in_line, course_class)


# signal trigger for auto confirmation email to pending student after admin change class status
@receiver(pre_save, sender=CourseClass)
def class_old_status(sender, instance, **kwargs):
    if instance.pk:
        old_instance = CourseClass.objects.get(pk=instance.pk)
        instance._old_class_status = old_instance.class_status


@receiver(post_save, sender=CourseClass)
def class_status_become_sending_confirmation_handler(sender, instance, **kwargs):
    old_class_status = getattr(instance, "_old_class_status", None)
    if (
        old_class_status != instance.class_status
        and instance.class_status == "SENDING_CONFIRMATIONS"
    ):
        qualify_registrations = (
            Registration.objects.filter(
                class_code=instance.class_code, status="PENDING"
            )
            .select_related("user")
            .order_by("choice", "registration_date")[: instance.max_students]
        )
        for registration in qualify_registrations:
            _issue_offer(registration, instance)


# signal trigger for registration accepted by student
@receiver(post_save, sender=Registration)
def registration_accepted(sender, instance, **kwargs):
    old_status = getattr(instance, "_old_status", None)
    if old_status != instance.status and instance.status == "ACCEPTED":
        student_other_choices = Registration.objects.exclude(pk=instance.pk).filter(
            user=instance.user, status__in=["PENDING_TEST", "PENDING", "OFFERED"]
        )
        for choice in student_other_choices:
            choice.status = "DROPPED"
            choice.dropped_reason = (
                "Automatically dropped upon accepting another class offer."
            )
            choice.save(update_fields=["status", "dropped_reason"])
        # assign student no.
        seq = Registration.objects.filter(
            class_code=instance.class_code, status__in=["ACCEPTED", "COMPLETED"]
        ).count()
        student_number = f"{instance.class_code}{seq:03d}"
        instance.class_student_no = student_number
        Registration.objects.filter(pk=instance.pk).update(
            class_student_no=student_number
        )
        student_profile = getattr(instance.user, "student_profile", None)
        if student_profile:
            student_profile.student_no = student_number
            student_profile.save(update_fields=["student_no"])
        # change class status base on accepted numbers
        course_class = CourseClass.objects.filter(
            class_code=instance.class_code
        ).first()
        if course_class:
            if seq >= course_class.max_students:
                course_class.class_status = "OPEN_FULL"
                course_class.save(update_fields=["class_status"])
                for reg in (
                    Registration.objects.select_related("user")
                    .exclude(pk=instance.pk)
                    .filter(
                        class_code=instance.class_code,
                        status__in=["PENDING_TEST", "PENDING", "OFFERED"],
                    )
                ):
                    reg.status, reg.dropped_reason = "DROPPED", "Class is full."
                    reg.save(update_fields=["status", "dropped_reason"])
                    Notification.objects.create(
                        recipient=reg.user,
                        message=f"Your application for '{course_class.class_name}' ({course_class.course.course_name}) has been dropped because the class is now full.",
                    )
                    send_class_full_registration_auto_drop_email(
                        reg.user.email,
                        reg.user.user_name,
                        course_class.course.course_name,
                        course_class.class_name,
                    )
            elif (
                seq >= course_class.min_students
                and course_class.class_status == "SENDING_CONFIRMATIONS"
            ):
                course_class.class_status = "OPEN_AVAILABLE"
                course_class.save(update_fields=["class_status"])


# signal trigger for wait list mechanism
@receiver(post_save, sender=Registration)
def offered_student_declined_dropped(sender, instance, **kwargs):
    old_status = getattr(instance, "_old_status", None)
    if old_status == "OFFERED" and instance.status in ["DECLINED", "DROPPED"]:
        course_class = (
            CourseClass.objects.select_related("course")
            .filter(class_code=instance.class_code)
            .first()
        )
        if course_class and course_class.class_status in [
            "SENDING_CONFIRMATIONS",
            "OPEN_AVAILABLE",
        ]:
            next_in_line = (
                Registration.objects.filter(
                    class_code=instance.class_code, status="PENDING"
                )
                .select_related("user")
                .order_by("choice", "registration_date")
                .first()
            )
            if next_in_line:
                _issue_offer(next_in_line, course_class)
