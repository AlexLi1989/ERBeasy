from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.views import _redirect_by_role
from courses.models import Course, CourseClass
from student.models import Notification, Registration

from .models import School

PUBLIC_CLASS_STATUSES = [
    CourseClass.ClassStatus.RECRUITING,
    CourseClass.ClassStatus.READY_FOR_CONFIRMATION,
    CourseClass.ClassStatus.SENDING_CONFIRMATIONS,
    CourseClass.ClassStatus.OPEN_AVAILABLE,
    CourseClass.ClassStatus.OPEN_FULL,
]


def school_list(request):
    schools = School.objects.filter(is_active=True).annotate(
        public_class_count=Count(
            "classes",
            filter=Q(classes__class_status__in=PUBLIC_CLASS_STATUSES),
            distinct=True,
        )
    )
    query = request.GET.get("q", "").strip()
    if query:
        schools = schools.filter(
            Q(school_name__icontains=query)
            | Q(school_code__icontains=query)
            | Q(school_address__icontains=query)
        )
    paginator = Paginator(schools.order_by("school_name"), 6)
    return render(
        request,
        "school/school_list.html",
        {
            "page_obj": paginator.get_page(request.GET.get("page")),
            "query": query,
        },
    )


def school_detail(request, school_code):
    school = get_object_or_404(School, school_code=school_code.upper(), is_active=True)
    classes = (
        CourseClass.objects.select_related("course", "school")
        .filter(school=school, class_status__in=PUBLIC_CLASS_STATUSES)
        .order_by("class_start_date")
    )
    return render(
        request, "school/school_detail.html", {"school": school, "classes": classes}
    )


@login_required
def dashboard(request):
    if request.user.user_type != "SCHOOL_ADMIN" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    school = request.user.school
    course_classes = list(
        CourseClass.objects.select_related("course")
        .filter(school=school)
        .order_by("-id")
    )
    class_codes = [c.class_code for c in course_classes if c.class_code]
    status_counts = (
        Registration.objects.filter(class_code__in=class_codes)
        .values("class_code", "status")
        .annotate(total=Count("id"))
    )
    status_dict = {}
    for row in status_counts:
        status_dict.setdefault(row["class_code"], {})[row["status"]] = row["total"]
    for course_class in course_classes:
        counts = status_dict.get(course_class.class_code, {})
        course_class.pending_count = counts.get("PENDING", 0)
        course_class.offered_count = counts.get("OFFERED", 0)
        course_class.accepted_count = counts.get("ACCEPTED", 0)
    notifications = Notification.objects.filter(recipient=request.user).order_by(
        "-created_at"
    )
    context = {
        "school": school,
        "course_classes": course_classes,
        "notifications": notifications,
    }
    return render(request, "school/dashboard.html", context)


@login_required
def create_class(request):
    if request.user.user_type != "SCHOOL_ADMIN" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    effective_courses = Course.objects.filter(
        course_expiry_date__gte=timezone.localdate()
    )
    context = {
        "effective_courses": effective_courses,
        "form_data": {},
    }
    if request.method == "POST":
        context["form_data"] = request.POST
        course_code = request.POST["course_code"]
        class_name = request.POST["class_name"]
        teacher = request.POST["teacher"]
        min_students = request.POST["min_students"]
        max_students = request.POST["max_students"]
        class_start_date = request.POST["class_start_date"]
        class_end_date = request.POST["class_end_date"]
        reg_expiry_date = request.POST["reg_expiry_date"]
        venue = request.POST["venue"]
        course_class = CourseClass(
            school=request.user.school,
            course_id=course_code,
            class_name=class_name,
            teacher=teacher,
            min_students=min_students,
            max_students=max_students,
            class_start_date=class_start_date,
            class_end_date=class_end_date,
            reg_expiry_date=reg_expiry_date,
            venue=venue,
            class_status="PENDING_APPROVAL",
        )
        try:
            course_class.full_clean()
            course_class.save()
            messages.success(request, "Class submitted for approval!")
            return redirect("school:dashboard")
        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)
            return render(request, "school/classes/create.html", context)
    else:
        return render(request, "school/classes/create.html", context)


@login_required
def edit_class(request, class_id):
    if request.user.user_type != "SCHOOL_ADMIN" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    course_class = get_object_or_404(
        CourseClass, pk=class_id, school=request.user.school
    )
    if course_class.class_status != "PENDING_APPROVAL":
        messages.error(request, "Cannot edit class that is not pending approval.")
        return redirect("school:dashboard")
    context = {
        "course_class": course_class,
        "form_data": {},
    }
    if request.method == "POST":
        context["form_data"] = request.POST
        course_class.teacher = request.POST["teacher"]
        course_class.min_students = request.POST["min_students"]
        course_class.max_students = request.POST["max_students"]
        course_class.class_start_date = request.POST["class_start_date"]
        course_class.class_end_date = request.POST["class_end_date"]
        course_class.reg_expiry_date = request.POST["reg_expiry_date"]
        course_class.venue = request.POST["venue"]
        try:
            course_class.full_clean()
            course_class.save()
            messages.success(request, "Class updated!")
            return redirect("school:dashboard")
        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)
            return render(request, "school/classes/edit.html", context)
    else:
        return render(request, "school/classes/edit.html", context)


@login_required
def send_confirmation(request, class_id):
    if request.user.user_type != "SCHOOL_ADMIN" or request.user.must_change_password:
        return _redirect_by_role(request.user)
    course_class = get_object_or_404(
        CourseClass, pk=class_id, school=request.user.school
    )
    if course_class.class_status != "READY_FOR_CONFIRMATION":
        messages.error(request, "Cannot update class status.")
        return redirect("school:dashboard")
    if request.method == "POST":
        course_class.class_status = "SENDING_CONFIRMATIONS"
        course_class.save(update_fields=["class_status"])
        messages.success(request, "Confirmation offers sent!")
        return redirect("school:dashboard")
    else:
        return redirect("school:dashboard")


@login_required
def delete_notification(request, notification_id):
    if request.method == "POST":
        notification = get_object_or_404(
            Notification, pk=notification_id, recipient=request.user
        )
        notification.delete()
    return redirect(request.META.get("HTTP_REFERER") or "school:dashboard")


@login_required
def clear_notifications(request):
    if request.method == "POST":
        Notification.objects.filter(recipient=request.user).delete()
        messages.info(request, "All notifications cleared.")
    return redirect(request.META.get("HTTP_REFERER") or "school:dashboard")


# school profile crud
@login_required
def edit_profile(request):
    if request.user.user_type != "SCHOOL_ADMIN" or request.user.must_change_password:
        return _redirect_by_role(request.user)

    school = get_object_or_404(School, school_code=request.user.school.school_code)
    if request.method == "POST":
        school.school_name = request.POST.get("school_name", school.school_name).strip()
        school.school_address = request.POST.get(
            "school_address", school.school_address
        ).strip()
        school.phone_no = request.POST.get("phone_no", school.phone_no).strip()

        # record photos to be deleted
        files_to_delete = []

        # main photo logic
        if "main_image" in request.FILES:
            old_main = school.main_image
            # protect default pic
            if old_main and old_main.name != "ERBeasy/school-default":
                files_to_delete.append(old_main)
            school.main_image = request.FILES["main_image"]

        for i in range(1, 7):
            field_name = f"gallery_image_{i}"
            old_img = getattr(school, field_name)
            remove_flag = request.POST.get(f"remove_{field_name}") == "on"

            if remove_flag:
                if old_img:
                    files_to_delete.append(old_img)
                setattr(school, field_name, None)
            elif field_name in request.FILES:
                if old_img:
                    files_to_delete.append(old_img)
                setattr(school, field_name, request.FILES[field_name])

        try:
            # check for 5mb size
            school.full_clean()
            school.save()
            # clear old images
            for file in files_to_delete:
                file.delete(save=False)
            messages.success(request, "School profile and photos updated successfully!")
            return redirect("school:dashboard")
        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

    gallery = [
        {
            "index": i,
            "field_name": f"gallery_image_{i}",
            "image": getattr(school, f"gallery_image_{i}"),
        }
        for i in range(1, 7)
    ]
    context = {
        "school": school,
        "gallery": gallery,
    }
    return render(
        request,
        "school/edit_profile.html",
        context,
    )
