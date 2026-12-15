from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Course, CourseClass

PUBLIC_CLASS_STATUSES = [
    CourseClass.ClassStatus.RECRUITING,
    CourseClass.ClassStatus.READY_FOR_CONFIRMATION,
    CourseClass.ClassStatus.SENDING_CONFIRMATIONS,
    CourseClass.ClassStatus.OPEN_AVAILABLE,
    CourseClass.ClassStatus.OPEN_FULL,
]


def course_list(request):
    courses = Course.objects.all()
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    course_type = request.GET.get("course_type", "").strip()
    study_mode = request.GET.get("study_mode", "").strip()
    if query:
        courses = courses.filter(
            Q(course_name__icontains=query)
            | Q(course_code__icontains=query)
            | Q(course_description__icontains=query)
        )
    if category:
        courses = courses.filter(category=category)
    if course_type:
        courses = courses.filter(course_type=course_type)
    if study_mode in Course.StudyMode.values:
        courses = courses.filter(study_mode=study_mode)
    paginator = Paginator(courses.order_by("course_name"), 12)
    return render(
        request,
        "courses/course_list.html",
        {
            "page_obj": paginator.get_page(request.GET.get("page")),
            "categories": Course.objects.order_by("category")
            .values_list("category", flat=True)
            .distinct(),
            "course_types": Course.objects.order_by("course_type")
            .values_list("course_type", flat=True)
            .distinct(),
            "study_modes": Course.StudyMode.choices,
            "query": query,
            "selected_category": category,
            "selected_course_type": course_type,
            "selected_study_mode": study_mode,
        },
    )


def course_detail(request, course_code):
    course = get_object_or_404(Course, course_code=course_code.upper())
    classes = (
        CourseClass.objects.select_related("school", "course")
        .filter(course=course, class_status__in=PUBLIC_CLASS_STATUSES)
        .order_by("class_start_date")
    )
    return render(
        request, "courses/course_detail.html", {"course": course, "classes": classes}
    )


def class_detail(request, pk):
    course_class = get_object_or_404(
        CourseClass.objects.select_related("course", "school"),
        pk=pk,
        class_status__in=PUBLIC_CLASS_STATUSES,
    )
    saved = (
        request.user.is_authenticated
        and request.user.saved_classes.filter(pk=course_class.pk).exists()
    )
    return render(
        request,
        "courses/class_detail.html",
        {"course_class": course_class, "saved": saved},
    )


def class_detail_apply(request, class_id):
    course_class = get_object_or_404(
        CourseClass.objects.select_related("course", "school"),
        pk=class_id,
        class_status__in=PUBLIC_CLASS_STATUSES,
    )
    saved = (
        request.user.is_authenticated
        and request.user.saved_classes.filter(pk=course_class.pk).exists()
    )
    return render(
        request,
        "courses/class_detail_apply_step1.html",
        {"course_class": course_class, "saved": saved},
    )


def test_hub(request, student_id):
    pass
