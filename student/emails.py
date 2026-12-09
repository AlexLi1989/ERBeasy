from django.conf import settings
from django.core.mail import send_mail


def send_class_approval_request_email(
    admin_email, admin_name, class_label, course_name
):
    subject = f"【ERBeasy】 class approval notification：{class_label}"
    message = (
        f"Hello，{admin_name}\n\n"
        f"New class 「'{class_label}' ({course_name})」 requires your approval. Please log in your ERBeasy account for further processing.\n\n"
        f"Regards,\n"
        f"ERBeasy team"
    )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[admin_email],
        fail_silently=False,
    )
