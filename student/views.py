from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.views import _redirect_by_role
from courses.models import CourseClass

from .models import Notification, Registration


# Create your views here.
@login_required
def dashboard(request):
    if request.user.user_type != "STUDENT" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    registrations = list(Registration.objects.filter(user=request.user))
    class_codes = [r.class_code for r in registrations]
    course_classes = CourseClass.objects.select_related("course", "school").filter(
        class_code__in=class_codes
    )
    class_dict = {c.class_code: c for c in course_classes}
    for registration in registrations:
        registration.course_class = class_dict.get(registration.class_code)
        if registration.status in {"PENDING_TEST", "PENDING", "OFFERED"}:
            registration.tag = "active_registration"
        elif registration.status in {"TEST_FAILED", "DECLINED", "DROPPED", "COMPLETED"}:
            registration.tag = "history_registration"
        elif registration.status == "ACCEPTED":
            registration.tag = "enrolled_registration"
    saved_classes = request.user.saved_classes.select_related("course", "school").all()
    notifications = Notification.objects.filter(recipient=request.user)
    context = {
        "registrations": registrations,
        "saved_classes": saved_classes,
        "notifications": notifications,
    }
    return render(request, "student/dashboard.html", context)


@login_required
def drop_registration(request, registration_id):
    if request.user.user_type != "STUDENT" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    if request.method == "POST":
        registration = get_object_or_404(
            Registration, pk=registration_id, user=request.user
        )
        if registration.status == "PENDING":
            registration.status = "DROPPED"
            registration.dropped_reason = "Dropped by student."
            registration.save(update_fields=["status", "dropped_reason"])
            messages.info(request, "Class registration dropped.")
            return redirect("student:dashboard")
        else:
            messages.error(request, "Cannot drop this registration.")
            return redirect("student:dashboard")

    else:
        return redirect("student:dashboard")


@login_required
def decline_offer(request, registration_id):
    if request.user.user_type != "STUDENT" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    if request.method == "POST":
        registration = get_object_or_404(
            Registration, pk=registration_id, user=request.user
        )
        if registration.status == "OFFERED":
            registration.status = "DECLINED"
            registration.dropped_reason = "Offer declined by student."
            registration.save(update_fields=["status", "dropped_reason"])
            messages.info(request, "Class registration declined.")
            return redirect("student:dashboard")
        else:
            messages.error(request, "Cannot decline this offer.")
            return redirect("student:dashboard")

    else:
        return redirect("student:dashboard")


@login_required
def confirm_offer_no_payment(request, registration_id):
    now = timezone.now()
    if request.user.user_type != "STUDENT" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    if request.method == "POST":
        registration = get_object_or_404(
            Registration, pk=registration_id, user=request.user
        )
        if (
            registration.status == "OFFERED"
            and registration.course_fee == 0
            and registration.offer_expires_at > now
        ):
            registration.status = "ACCEPTED"
            registration.payment_status = "NOT_REQUIRED"
            registration.pay_amount = 0
            registration.save(update_fields=["status", "payment_status", "pay_amount"])
            messages.info(request, "Class offer confirmed.")
            return redirect("student:dashboard")
        else:
            messages.error(request, "Cannot confirm this offer.")
            return redirect("student:dashboard")

    else:
        return redirect("student:dashboard")


@login_required
def confirm_offer_with_payment(request, registration_id):
    now = timezone.now()
    if request.user.user_type != "STUDENT" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    if request.method == "POST":
        registration = get_object_or_404(
            Registration, pk=registration_id, user=request.user
        )
        if (
            registration.status == "OFFERED"
            and registration.course_fee > 0
            and registration.offer_expires_at > now
        ):
            # stripe payment logic here
            # successful route
            registration.status = "ACCEPTED"
            registration.payment_status = "PAID"
            registration.pay_amount = registration.course_fee
            registration.payment_date = timezone.now()
            registration.pay_by = "stripe"  # insert stripe result?
            registration.save(
                update_fields=[
                    "status",
                    "payment_status",
                    "pay_amount",
                    "payment_date",
                    "pay_by",
                ]
            )
            messages.info(request, "Payment received and class offer confirmed.")
            return redirect("student:dashboard")
            # failed route
        else:
            messages.error(request, "Cannot confirm this offer.")
            return redirect("student:dashboard")

    else:
        return redirect("student:dashboard")
