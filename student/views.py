from decimal import Decimal

import stripe
from django.conf import settings
from django.contrib import auth, messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string

from accounts.models import User
from accounts.views import _redirect_by_role
from courses.models import CourseClass
from student.emails import (
    send_application_received_email,
    send_auto_account_and_application_email,
)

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


# registration crud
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
        now = timezone.now()
        registration = get_object_or_404(
            Registration, pk=registration_id, user=request.user
        )
        # not fit requirement
        if (
            registration.status != "OFFERED"
            and registration.course_fee <= 0
            and registration.offer_expires_at <= now
        ):
            messages.error(request, "Cannot confirm this offer.")
            return redirect("student:dashboard")
        course_class = (
            CourseClass.objects.select_related("course")
            .filter(class_code=registration.class_code)
            .first()
        )
        if not course_class:
            messages.error(request, "Invalid class record. Please try again later.")
            return redirect("student:dashboard")
        if course_class and course_class.class_status in [
            "SENDING_CONFIRMATIONS",
            "OPEN_AVAILABLE",
        ]:
            item_name = f"{course_class.course.course_name} ({course_class.class_name})"
            stripe.api_key = settings.STRIPE_SECRET_KEY
            success_base = request.build_absolute_uri(
                reverse("student:payment_success", args=[registration.id])
            )
            cancel_url = request.build_absolute_uri(
                reverse("student:payment_cancel", args=[registration.id])
            )

            try:
                checkout_session = stripe.checkout.Session.create(
                    # payment_method_types=["card"],
                    # take away this line will enables dynamic payment method
                    line_items=[
                        {
                            "price_data": {
                                "currency": "hkd",
                                "unit_amount": int(registration.course_fee * 100),
                                "product_data": {
                                    "name": item_name,
                                    "description": f"Class Code: {registration.class_code}",
                                },
                            },
                            "quantity": 1,
                        }
                    ],
                    mode="payment",
                    customer_email=request.user.email,
                    metadata={
                        "registration_id": str(registration.id),
                        "user_id": str(request.user.id),
                    },
                    success_url=f"{success_base}?session_id={{CHECKOUT_SESSION_ID}}",
                    cancel_url=cancel_url,
                )
                return redirect(checkout_session.url, code=303)
            except Exception as e:
                messages.error(request, f"Stripe payment initialization failed: {e!s}")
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


# apply route
def apply_select(request):
    # kick non student user back to their dashboard from applying class
    if request.user.is_authenticated and request.user.user_type != "STUDENT":
        messages.error(request, "Only student user can apply for class.")
        return _redirect_by_role(request.user)
    # check for repeated applications again
    if (
        request.user.is_authenticated
        and Registration.objects.filter(
            user=request.user,
            status__in=["PENDING_TEST", "PENDING", "OFFERED", "ACCEPTED"],
        ).exists()
    ):
        messages.error(
            request,
            "You already have an active application or enrolled class in progress.",
        )
        return redirect("student:dashboard")
    recruiting_classes = (
        CourseClass.objects.select_related("course", "school")
        .filter(
            class_status__in=[
                "RECRUITING",
                "OPEN_AVAILABLE",
                "READY_FOR_CONFIRMATION",
                "SENDING_CONFIRMATIONS",
            ],
            reg_expiry_date__gte=timezone.localdate(),
        )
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


def _second_choice_options(request):
    first_choice = request.GET.get("choice_1", "").strip()
    recruiting_classes = (
        CourseClass.objects.select_related("course", "school")
        .filter(
            class_status__in=[
                "RECRUITING",
                "OPEN_AVAILABLE",
                "READY_FOR_CONFIRMATION",
                "SENDING_CONFIRMATIONS",
            ],
            reg_expiry_date__gte=timezone.localdate(),
        )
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


def apply_confirm(request):
    if request.user.is_authenticated and request.user.user_type != "STUDENT":
        messages.error(request, "Only student user can apply for class.")
        return _redirect_by_role(request.user)

    data = request.POST if request.method == "POST" else request.GET
    choice_1 = data.get("choice_1", "").strip()
    choice_2 = data.get("choice_2", "").strip() or None
    # preliminary check
    if not choice_1 or choice_1 == choice_2:
        messages.error(request, "Please select valid class choices.")
        return redirect("student:apply_select")

    open_statuses = [
        "RECRUITING",
        "OPEN_AVAILABLE",
        "READY_FOR_CONFIRMATION",
        "SENDING_CONFIRMATIONS",
    ]

    first_choice_class = (
        CourseClass.objects.select_related("course", "school")
        .filter(
            class_code=choice_1,
            class_status__in=open_statuses,
            reg_expiry_date__gte=timezone.localdate(),
        )
        .first()
    )
    second_choice_class = (
        CourseClass.objects.select_related("course", "school")
        .filter(
            class_code=choice_2,
            class_status__in=open_statuses,
            reg_expiry_date__gte=timezone.localdate(),
        )
        .first()
        if choice_2
        else None
    )
    # check for class existence
    if not first_choice_class or (choice_2 and not second_choice_class):
        messages.error(request, "Error loading class choices.")
        return redirect("student:apply_select")

    context = {
        "sex_choices": Student.Sex.choices,
        "employment_choices": Student.EmploymentStatus.choices,
        "salary_choices": Student.SalaryRange.choices,
        "first_choice_class": first_choice_class,
        "second_choice_class": second_choice_class,
    }
    if request.user.is_authenticated:
        context["student"] = getattr(request.user, "student_profile", None)

    if request.method == "GET":
        return render(request, "student/apply_confirm.html", context)

    new_employment_status = request.POST["employment_status"]
    new_salary_range = request.POST["salary_range"]
    is_new_account = False
    temp_password = None
    # logged in user route
    if request.user.is_authenticated:
        target_user = request.user
        student = get_object_or_404(Student, user=target_user)
    else:
        email = request.POST["email"].strip().lower()
        hkid = request.POST["hkid"].strip().upper()
        hkid_hash = Student.hash_hkid(hkid)
        existing_user = User.objects.filter(email=email).first()
        existing_student = Student.objects.filter(hkid_hash=hkid_hash).first()
        # check for mismatch
        if (
            (existing_user and not existing_student)
            or (existing_student and not existing_user)
            or (
                existing_user
                and existing_student
                and existing_student.user != existing_user
            )
        ):
            messages.error(
                request,
                "Email and HKID do not match with existing records.",
            )
            return redirect("student:apply_select")

        # check for un-logged in student
        target_user = existing_user
        student = existing_student

    # check for blacklist and duplication
    if target_user:
        selected_codes = [c for c in [choice_1, choice_2] if c]
        if Registration.objects.filter(
            user=target_user, class_code__in=selected_codes
        ).exists():
            messages.error(
                request,
                "You have already applied for one of the selected classes before.",
            )
            return redirect("student:apply_select")

        if Registration.objects.filter(
            user=target_user,
            status__in=["PENDING_TEST", "PENDING", "OFFERED", "ACCEPTED"],
        ).exists():
            messages.error(
                request,
                "You already have an active application or enrolled class in progress.",
            )
            return redirect(
                "student:dashboard"
                if request.user.is_authenticated
                else "accounts:login"
            )

    # happy path
    with transaction.atomic():
        # first time user
        if target_user is None:
            is_new_account = True
            temp_password = get_random_string(10)
            english_name = request.POST["english_name"].strip()
            mobile = request.POST["mobile"].strip()

            target_user = User.objects.create_user(
                email=email,
                password=temp_password,
                user_type="STUDENT",
                user_name=english_name,
                contact_no=mobile,
                must_change_password=True,
            )
            student = Student(
                user=target_user,
                english_name=english_name,
                chinese_name=request.POST.get("chinese_name", "").strip() or None,
                sex=request.POST["sex"],
                mobile=mobile,
                residential_address=request.POST["residential_address"].strip(),
                corresponding_address=(
                    request.POST.get("corresponding_address", "").strip() or None
                ),
                employment_status=new_employment_status,
                salary_range=new_salary_range,
            )
            student.set_hkid(hkid)
            student.save()
        # already have student profile
        else:
            update_fields = []
            if student.employment_status != new_employment_status:
                student.employment_status = new_employment_status
                update_fields.append("employment_status")
            if student.salary_range != new_salary_range:
                student.salary_range = new_salary_range
                update_fields.append("salary_range")
            if update_fields:
                student.save(update_fields=update_fields)

        choices_to_create = [(1, first_choice_class)]
        if second_choice_class:
            choices_to_create.append((2, second_choice_class))

        created_registrations = []
        date_prefix = timezone.now().strftime("%Y%m%d")
        # cal for fee tier and payment status
        for choice_num, course_class in choices_to_create:
            if new_salary_range == "HIGH":
                fee = course_class.course.course_fee
            elif new_salary_range == "MIDDLE":
                fee = course_class.course.course_subsidize_fee
            else:
                fee = Decimal("0.00")

            payment_status = (
                Registration.PaymentStatus.NOT_REQUIRED
                if fee == Decimal("0.00")
                else Registration.PaymentStatus.UNPAID
            )

            # test status
            if course_class.course.test_needed:
                test_status = "PENDING_TEST"
                reg_status = "PENDING_TEST"
            else:
                test_status = "N/A"
                reg_status = "PENDING"

            reg_no = f"REG{date_prefix}{get_random_string(5).upper()}"
            reg = Registration.objects.create(
                registration_no=reg_no,
                user=target_user,
                class_code=course_class.class_code,
                choice=choice_num,
                test_status=test_status,
                course_fee=fee,
                payment_status=payment_status,
                status=reg_status,
            )
            created_registrations.append(reg)

    # send emails
    if is_new_account:
        send_auto_account_and_application_email(
            target_user.email,
            target_user.user_name,
            temp_password,
            created_registrations,
        )
    else:
        send_application_received_email(
            target_user.email,
            target_user.user_name,
            created_registrations,
        )
    # save the registration id created just now into session for test hub's use
    request.session["recent_registration_ids"] = [
        registration.id for registration in created_registrations
    ]

    # send user to test hub if test needed
    if any(
        registration.status == "PENDING_TEST" for registration in created_registrations
    ):
        messages.success(
            request,
            "Application submitted! Please complete the required entrance test(s) below.",
        )
        return redirect("courses:test_hub")

    messages.success(request, "Application submitted successfully!")
    if request.user.is_authenticated:
        return redirect("student:dashboard")
    return redirect("accounts:login")


@login_required
def toggle_save_class(request, class_id):
    user = request.user
    if request.method == "POST" and user.user_type == "STUDENT":
        course_class = get_object_or_404(CourseClass, pk=class_id)
        if user.saved_classes.filter(pk=class_id).exists():
            user.saved_classes.remove(course_class)
        else:
            user.saved_classes.add(course_class)

    return redirect(request.META.get("HTTP_REFERER") or "student:dashboard")


# notification crud
@login_required
def delete_notification(request, notification_id):
    if request.method == "POST":
        notification = get_object_or_404(
            Notification, pk=notification_id, recipient=request.user
        )
        notification.delete()
    return redirect(request.META.get("HTTP_REFERER") or "student:dashboard")


@login_required
def clear_notifications(request):
    if request.method == "POST":
        Notification.objects.filter(recipient=request.user).delete()
        messages.info(request, "All notifications cleared.")
    return redirect(request.META.get("HTTP_REFERER") or "student:dashboard")


# stripe logic
@login_required
def payment_success(request, registration_id):
    if request.user.user_type != "STUDENT" or request.user.must_change_password:
        return _redirect_by_role(request.user)

    registration = get_object_or_404(
        Registration, pk=registration_id, user=request.user
    )
    # redirect away if user f5 success page
    if registration.status == "ACCEPTED" and registration.payment_status == "PAID":
        return redirect("student:dashboard")

    session_id = request.GET.get("session_id")
    if not session_id:
        messages.error(request, "Missing payment verification session.")
        return redirect("student:dashboard")
    # double confirm with stripe server
    stripe.api_key = settings.STRIPE_SECRET_KEY
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        if session.payment_status == "paid" and session.metadata.to_dict().get(
            "registration_id"
        ) == str(registration.id):
            registration.status = "ACCEPTED"
            registration.payment_status = "PAID"
            registration.pay_amount = registration.course_fee
            registration.payment_date = timezone.now()
            registration.pay_by = "Stripe"
            registration.save(
                update_fields=[
                    "status",
                    "payment_status",
                    "pay_amount",
                    "payment_date",
                    "pay_by",
                ]
            )
            messages.success(
                request, "Payment successful and class enrollment is confirmed."
            )
        else:
            messages.error(request, "Payment verification failed.")
    except Exception as e:
        messages.error(request, f"Error verifying payment: {e!s}")

    return redirect("student:dashboard")


@login_required
def payment_cancel(request, registration_id):
    if request.user.user_type != "STUDENT" or request.user.must_change_password:
        return _redirect_by_role(request.user)

    messages.warning(
        request,
        "Payment cancelled.",
    )
    return redirect("student:dashboard")
