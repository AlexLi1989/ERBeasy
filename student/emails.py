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


def send_auto_account_and_application_email(
    student_email, user_name, temp_password, registrations
):
    subject = "[ERBeasy] Application Received & Account Created"
    choices_text = "\n".join(
        [f"- Choice #{r.choice}: {r.class_code} ({r.status})" for r in registrations]
    )
    message = (
        f"Hi {user_name},\n\n"
        f"Thank you for applying through ERBeasy. We have created a student account for you to track your application.\n\n"
        f"Login Email: {student_email}\n"
        f"Temporary Password: {temp_password}\n"
        f"(You will be required to change this password upon your first login.)\n\n"
        f"Your Selected Classes:\n{choices_text}\n\n"
        f"Regards,\n"
        f"ERBeasy Team"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[student_email],
        fail_silently=False,
    )


def send_application_received_email(student_email, user_name, registrations):
    subject = "[ERBeasy] Class Application Received"
    choices_text = "\n".join(
        [f"- Choice #{r.choice}: {r.class_code} ({r.status})" for r in registrations]
    )
    message = (
        f"Hi {user_name},\n\n"
        f"We have received your class application on ERBeasy:\n\n"
        f"{choices_text}\n\n"
        f"You can log in to your Student Dashboard at any time to check your status.\n\n"
        f"Regards,\n"
        f"ERBeasy Team"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[student_email],
        fail_silently=False,
    )


def send_class_approved_by_erb_email(
    recipient_email, recipient_name, class_label, course_name
):
    subject = f"[ERBeasy] Class Approved: {class_label} ({course_name})"
    message = (
        f"Dear {recipient_name},\n\n"
        f"Good news! Your proposed class '{class_label}' for the course "
        f"'{course_name}' has been approved by ERB Admin.\n\n"
        f"The class status is now set to RECRUITING and is open for student registration. "
        f"You can monitor enrollment progress and student numbers anytime on your School Dashboard.\n\n"
        f"Best regards,\n"
        f"ERBeasy Administration Team"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient_email],
        fail_silently=False,
    )


def send_class_full_registration_auto_drop_email(
    email, user_name, course_name, class_name
):
    subject = f"[ERBeasy] Registration Dropped : {course_name} ({class_name})"
    message = (
        f"Hi {user_name},\n\n"
        f"Your registration for {course_name} ({class_name}) was unsuccessful as the class is now full.\n"
        f"Please log in to your ERBeasy Dashboard to explore other open classes.\n\n"
        f"Regards,\n\n"
        f"ERBeasy Team"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=True,
    )
