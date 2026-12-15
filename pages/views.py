from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render

from courses.models import Course, CourseClass

from .models import Announcement

PUBLIC_CLASS_STATUSES = [
    CourseClass.ClassStatus.RECRUITING,
    CourseClass.ClassStatus.READY_FOR_CONFIRMATION,
    CourseClass.ClassStatus.SENDING_CONFIRMATIONS,
    CourseClass.ClassStatus.OPEN_AVAILABLE,
    CourseClass.ClassStatus.OPEN_FULL,
]


def index(request):
    featured_courses = Course.objects.order_by("course_name")[:6]
    upcoming_classes = (
        CourseClass.objects.select_related("course", "school")
        .filter(class_status__in=PUBLIC_CLASS_STATUSES)
        .order_by("class_start_date")[:6]
    )
    announcements = Announcement.objects.filter(is_active=True)[:4]
    categories = (
        Course.objects.exclude(category="")
        .values_list("category", flat=True)
        .distinct()
        .order_by("category")[:3]
    )
    return render(
        request,
        "pages/index.html",
        {
            "featured_courses": featured_courses,
            "upcoming_classes": upcoming_classes,
            "announcements": announcements,
            "categories": categories,
        },
    )


def news(request):
    # Michael add announcements
    announcements = Announcement.objects.filter(is_active=True).order_by(
        "-published_at"
    )
    ## org ## paginator = Paginator(Announcement.objects.filter(is_active=True), 10)
    # Michael modify paginator
    paginator = Paginator(
        Announcement.objects.filter(is_active=True).order_by("-published_at"), 6
    )
    return render(
        request,
        "pages/news.html",
        {
            "page_obj": paginator.get_page(request.GET.get("page")),
            "announcements": announcements,
        },
    )


def search(request):
    query = request.GET.get("q", "").strip()
    courses = Course.objects.none()
    classes = CourseClass.objects.none()
    if query:
        courses = Course.objects.filter(
            Q(course_name__icontains=query)
            | Q(course_code__icontains=query)
            | Q(course_description__icontains=query)
            | Q(category__icontains=query)
            | Q(course_type__icontains=query)
        ).order_by("course_name")
        classes = (
            CourseClass.objects.select_related("course", "school")
            .filter(class_status__in=PUBLIC_CLASS_STATUSES)
            .filter(
                Q(class_name__icontains=query)
                | Q(class_code__icontains=query)
                | Q(teacher__icontains=query)
                | Q(venue__icontains=query)
                | Q(course__course_name__icontains=query)
                | Q(course__category__icontains=query)
                | Q(school__school_name__icontains=query)
            )
            .order_by("class_start_date")
        )
    return render(
        request,
        "pages/search_results.html",
        {
            "query": query,
            "courses": courses,
            "classes": classes,
        },
    )


def how_it_works(request):
    return render(request, "pages/how_it_works.html")


def contact(request):
    return render(request, "pages/contact.html")
