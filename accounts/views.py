from django.contrib import auth, messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect, render

from student.models import Student


def _redirect_by_role(user):
    if getattr(user, "must_change_password", False):
        return redirect("accounts:password_reset")
    if user.user_type == "STUDENT":
        return redirect("student:dashboard")
    elif user.user_type == "SCHOOL_ADMIN":
        return redirect("school:dashboard")
    elif user.user_type == "ERB_ADMIN":
        return redirect("/admin/")
    return redirect("/")


# Create your views here.
@login_required
def login(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    if request.method == "POST":
        email = request.POST["email"].lower().strip()
        password = request.POST["password"]
        user = auth.authenticate(request, email=email, password=password)
        if user is not None:
            auth.login(request, user)
            messages.success(request, "You are now logged in!")
            if user.must_change_password:
                return redirect("accounts:password_reset")
            else:
                return _redirect_by_role(user)
        else:
            messages.error(request, "Incorrect credentials!")
            return render(request, "accounts/login.html")

    else:
        return render(request, "accounts/login.html")


def logout(request):
    if request.method == "POST":
        auth.logout(request)
        return redirect("pages:index")
    else:
        return redirect(request, "pages:index")


def password_reset(request):
    user = request.user
    if not getattr(user, "must_change_password", False):
        return _redirect_by_role(user)

    if request.method == "POST":
        new_password = request.POST["new_password"]
        confirm_password = request.POST["confirm_password"]
        if new_password == confirm_password:
            try:
                validate_password(new_password, user=user)
            except ValidationError as e:
                for error in e.messages:
                    messages.error(request, error)
                return render(request, "accounts/password_reset.html")
            user.set_password(new_password)
            user.must_change_password = False
            user.save(update_fields=["password", "must_change_password"])
            messages.success(
                request,
                "Password updated successfully! Please log in again with your new password.",
            )
            return redirect("accounts:login")

        else:
            messages.error(request, "Confirm password does not match!")
            return render(request, "accounts/password_reset.html")

    else:
        return render(request, "accounts/password_reset.html")


def register(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)
    context = {
        "sex_choices": Student.Sex.choices,
        "employment_choices": Student.EmploymentStatus.choices,
        "salary_choices": Student.SalaryRange.choices,
        "form_data": {},
    }
    if request.method == "POST":
        context["form_data"] = request.POST
        mobile = request.POST["mobile"]
        english_name = request.POST["english_name"]
        chinese_name = request.POST.get("chinese_name", "").strip() or None
        hkid = request.POST["hkid"]
        hkid_hash = Student.hash_hkid(hkid)
        sex = request.POST["sex"]
        residential_address = request.POST["residential_address"]
        corresponding_address = (
            request.POST.get("corresponding_address", "").strip() or None
        )
        employment_status = request.POST["employment_status"]
        salary_range = request.POST["salary_range"]
        email = request.POST["email"].lower().strip()
        password = request.POST["password"]
        confirm_password = request.POST["confirm_password"]
        if password == confirm_password:
            if User.objects.filter(email=email).exists():
                messages.error(request, "This email has been registered!")
                return render(request, "accounts/register.html", context)
            if Student.objects.filter(hkid_hash=hkid_hash).exists():
                messages.error(request, "This hkid has been registered!")
                return render(request, "accounts/register.html", context)
            try:
                validate_password(password)
                with transaction.atomic():
                    user = User.objects.create_user(
                        email=email,
                        password=password,
                        user_type="STUDENT",
                        user_name=english_name,
                        contact_no=mobile,
                    )
                    student = Student(
                        user=user,
                        english_name=english_name,
                        chinese_name=chinese_name,
                        sex=sex,
                        mobile=mobile,
                        residential_address=residential_address,
                        corresponding_address=corresponding_address,
                        employment_status=employment_status,
                        salary_range=salary_range,
                    )
                    student.set_hkid(hkid)
                    student.save()
                messages.success(request, "You are now registered!")
                auth.login(request, user)
                return redirect("student:dashboard")
            except ValidationError as e:
                for error in e.messages:
                    messages.error(request, error)
                return render(request, "accounts/register.html", context)

        else:
            messages.error(request, "Confirm password does not match!")
            return render(request, "accounts/register.html", context)
    else:
        return render(request, "accounts/register.html", context)
