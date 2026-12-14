from decimal import Decimal

from django.contrib import auth, messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.views import _redirect_by_role
from courses.models import CourseClass

from .models import Notification, Registration, Student


# Create your views here.
@login_required
def dashboard(request):
    if request.user.user_type != "STUDENT" or request.user.must_change_password:
        return _redirect_by_role(request.user)

    registrations = list(
        Registration.objects.filter(user=request.user).order_by("-registration_date")
    )
    class_codes = [r.class_code for r in registrations]
    course_classes = CourseClass.objects.select_related("course", "school").filter(
        class_code__in=class_codes
    )
    class_dict = {c.class_code: c for c in course_classes}

    active_registrations = []
    enrolled_registrations = []
    history_registrations = []

    for registration in registrations:
        registration.course_class = class_dict.get(registration.class_code)
        if registration.status in {"PENDING_TEST", "PENDING", "OFFERED"}:
            active_registrations.append(registration)
        elif registration.status == "ACCEPTED":
            enrolled_registrations.append(registration)
        elif registration.status in {"TEST_FAILED", "DECLINED", "DROPPED", "COMPLETED"}:
            history_registrations.append(registration)

    saved_classes = request.user.saved_classes.select_related("course", "school").all()
    notifications = Notification.objects.filter(recipient=request.user).order_by(
        "-created_at"
    )

    context = {
        "active_registrations": active_registrations,
        "enrolled_registrations": enrolled_registrations,
        "history_registrations": history_registrations,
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


@login_required
def edit_profile(request):
    if request.user.user_type != "STUDENT" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    student = get_object_or_404(Student, user=request.user)
    context = {
        "student": student,
        "sex_choices": Student.Sex.choices,
        "employment_choices": Student.EmploymentStatus.choices,
        "salary_choices": Student.SalaryRange.choices,
    }
    if request.method == "POST":
        # differentiate by input "action"
        action = request.POST.get("action")
        #  personal profile
        if action == "edit_profile":
            mobile = request.POST["mobile"].strip()
            residential_address = request.POST["residential_address"].strip()
            corresponding_address = (
                request.POST.get("corresponding_address", "").strip() or None
            )
            employment_status = request.POST["employment_status"]
            salary_range = request.POST["salary_range"]
            with transaction.atomic():
                user = request.user
                user.contact_no = mobile
                user.save(update_fields=["contact_no"])
                student.mobile = mobile
                student.residential_address = residential_address
                student.corresponding_address = corresponding_address
                student.employment_status = employment_status
                # in case if student changed salary range
                old_salary_range = student.salary_range
                student.salary_range = salary_range
                if old_salary_range != salary_range:
                    registrations = list(
                        Registration.objects.filter(
                            user=request.user,
                            status__in=[
                                "PENDING_TEST",
                                "PENDING",
                                "OFFERED",
                            ],
                        ).exclude(payment_status="PAID")
                    )
                    class_codes = [r.class_code for r in registrations]
                    course_classes = CourseClass.objects.select_related(
                        "course"
                    ).filter(class_code__in=class_codes)
                    class_dict = {c.class_code: c for c in course_classes}
                    for registration in registrations:
                        registration.course_class = class_dict.get(
                            registration.class_code
                        )
                        if registration.course_class:
                            if salary_range == "HIGH":
                                registration.course_fee = (
                                    registration.course_class.course.course_fee
                                )
                            elif salary_range == "MIDDLE":
                                registration.course_fee = registration.course_class.course.course_subsidize_fee
                            elif salary_range == "LOW":
                                registration.course_fee = Decimal("0.00")
                            registration.save(update_fields=["course_fee"])

                student.save(
                    update_fields=[
                        "mobile",
                        "residential_address",
                        "corresponding_address",
                        "employment_status",
                        "salary_range",
                    ]
                )
                messages.success(request, "Profile updated successfully!")
                return redirect("student:dashboard")
        # change password
        elif action == "change_password":
            old_password = request.POST["old_password"]
            new_password = request.POST["new_password"]
            confirm_password = request.POST["confirm_password"]
            user = request.user
            if not user.check_password(old_password):
                messages.error(request, "Current password is incorrect!")
                return render(request, "student/edit_profile.html", context)
            if new_password != confirm_password:
                messages.error(request, "Confirm password does not match!")
                return render(request, "student/edit_profile.html", context)
            try:
                validate_password(new_password, user=user)
            except ValidationError as e:
                for error in e.messages:
                    messages.error(request, error)
                return render(request, "student/edit_profile.html", context)
            user.set_password(new_password)
            user.save(update_fields=["password"])
            auth.update_session_auth_hash(request, user)

            messages.success(request, "Password changed successfully!")
            return redirect("student:dashboard")
        else:
            return redirect("student:edit_profile")
    else:
        return render(request, "student/edit_profile.html", context)


def apply_select(request):
    # kick non student user back to their dashboard from applying class
    if request.user.is_authenticated and request.user.user_type != "STUDENT":
        messages.error(request, "Only student user can apply for class.")
        return _redirect_by_role(request.user)
    recruiting_classes = (
        CourseClass.objects.select_related("course", "school")
        .filter(class_status="RECRUITING", reg_expiry_date__gte=timezone.localdate())
        .order_by("course__course_code", "class_code")
    )
    preselected_first_choice = request.GET.get("choice_1", "").strip()
    second_choice_classes = (
        recruiting_classes.exclude(class_code=preselected_first_choice)
        if preselected_first_choice
        else recruiting_classes
    )
    context = {
        "recruiting_classes": recruiting_classes,
        "second_choice_classes": second_choice_classes,
        "preselected_first_choice": preselected_first_choice,
    }
    return render(request, "student/apply_select.html", context)


def second_choice_options(request):
    first_choice = request.GET.get("choice_1", "")
    recruiting_classes = (
        CourseClass.objects.select_related("course", "school")
        .filter(class_status="RECRUITING", reg_expiry_date__gte=timezone.localdate())
        .order_by("course__course_code", "class_code")
    )
    second_choice_classes = (
        recruiting_classes.exclude(class_code=first_choice)
        if first_choice
        else recruiting_classes
    )
    context = {
        "recruiting_classes": recruiting_classes,
        "second_choice_classes": second_choice_classes,
        "first_choice": first_choice,
    }
    return render(request, "student/partials/_second_choice_options.html", context)
