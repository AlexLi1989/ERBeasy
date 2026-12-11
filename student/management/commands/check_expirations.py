from django.core.management.base import BaseCommand
from django.utils import timezone

from courses.models import CourseClass
from student.emails import (
    send_class_cancellation_email,
    send_class_cancellation_email_with_refund,
)
from student.models import Notification, Registration


class Command(BaseCommand):
    help = "1. check and update expired class offer in registration, 2. check and update class not meeting min req, 3. check and update completed class"

    def handle(self, *args, **options):
        now = timezone.now()
        today = timezone.localdate()
        self.check_expired_offers(now)
        self.check_expired_class(today)
        self.check_completed_class(today)

    def check_expired_offers(self, now):
        expired_offers = Registration.objects.filter(
            status="OFFERED", offer_expires_at__lt=now
        )
        for expired_offer in expired_offers:
            expired_offer.status = "DECLINED"
            expired_offer.dropped_reason = "Offer expired"
            expired_offer.save(update_fields=["status", "dropped_reason"])

    def check_expired_class(self, today):
        expired_classes = CourseClass.objects.select_related("course").filter(
            class_status__in=[
                "PENDING_APPROVAL",
                "RECRUITING",
                "READY_FOR_CONFIRMATION",
                "SENDING_CONFIRMATIONS",
            ],
            reg_expiry_date__lt=today,
        )
        for expired_class in expired_classes:
            expired_class.class_status = "CANCELLED"
            expired_class.admin_remarks = "Unable to reach minimum confirmed students"
            expired_class.save(update_fields=["class_status", "admin_remarks"])
            pending_registrations = Registration.objects.select_related("user").filter(
                class_code=expired_class.class_code,
                status__in=["PENDING_TEST", "PENDING", "OFFERED", "ACCEPTED"],
            )
            for pending_registration in pending_registrations:
                Notification.objects.create(
                    recipient=pending_registration.user,
                    message=f"Class 「'{expired_class.class_name}' ({expired_class.course.course_name})」 cancelled due to not able to reach minimum confirmed students.",
                )
                pending_registration.status = "DROPPED"
                pending_registration.dropped_reason = "Class cancelled due to not able to reach minimum confirmed students"

                if pending_registration.payment_status == "PAID":
                    # todo: logic for stripe refund procedure
                    send_class_cancellation_email_with_refund(
                        pending_registration.user.email,
                        pending_registration.user.user_name,
                        expired_class.course.course_name,
                        expired_class.class_name,
                    )
                else:
                    send_class_cancellation_email(
                        pending_registration.user.email,
                        pending_registration.user.user_name,
                        expired_class.course.course_name,
                        expired_class.class_name,
                    )

                pending_registration.save(update_fields=["status", "dropped_reason"])

    def check_completed_class(self, today):
        completed_classes = CourseClass.objects.filter(
            class_status__in=[
                "OPEN_AVAILABLE",
                "OPEN_FULL",
            ],
            class_end_date__lt=today,
        )
        for completed_class in completed_classes:
            completed_class.class_status = "COMPLETED"
            completed_class.save(update_fields=["class_status"])
            Registration.objects.filter(
                class_code=completed_class.class_code, status="ACCEPTED"
            ).update(status="COMPLETED")
