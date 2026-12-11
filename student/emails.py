from django.conf import settings
from django.core.mail import send_mail


def send_class_approval_request_email(
    admin_email, admin_name, class_label, course_name
):
    subject = f"【ERBeasy】 class approval notification：{class_label}"
    message = (
        f"Hello，{admin_name}\n\n"
        f"New class 「'{class_label}' ({course_name})」 requires your approval. Please log in your ERBeasy account for further processing.\n\n"
        f"Regards,\n\n"
        f"ERBeasy Team"
    )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[admin_email],
        fail_silently=False,
    )


def send_student_confirmation_email(
    student_email, user_name, course_name, class_name, deadline
):
    subject = f"[ERBeasy] Course Offer: {course_name} ({class_name})"
    message = (
        f"Hi {user_name},\n\n"
        f"Congratulations! You have been offered a place in {course_name} ({class_name}).\n"
        f"Please log in to your ERBeasy Dashboard and click 'Pay & Confirm' before {deadline} to confirm your spot, or your offer will automatically expire.\n\n"
        f"Regards,\n\n"
        f"ERBeasy Team"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[student_email],
        fail_silently=False,
    )


def send_class_cancellation_email(email, user_name, course_name, class_name):
    subject = f"[ERBeasy] Class Cancelled: {course_name} ({class_name})"
    message = (
        f"Hi {user_name},\n\n"
        f"We regret to inform you that {course_name} ({class_name}) has been cancelled because it did not meet the minimum enrollment requirement.\n"
        f"Your registration for this class has been cancelled. If you would like to explore other available classes, please visit your ERBeasy Dashboard.\n\n"
        f"Regards,\n\n"
        f"ERBeasy Team"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )


def send_class_cancellation_email_with_refund(
    email, user_name, course_name, class_name
):
    subject = (
        f"[ERBeasy] Class Cancelled & Refund Processed: {course_name} ({class_name})"
    )
    message = (
        f"Hi {user_name},\n\n"
        f"We regret to inform you that {course_name} ({class_name}) has been cancelled because it did not meet the minimum enrollment requirement.\n"
        f"A full refund for your registration fee has been initiated and will be returned to your original payment method shortly. You can check the status in your ERBeasy Dashboard.\n\n"
        f"Regards,\n\n"
        f"ERBeasy Team"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )
