from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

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
    today = timezone.localdate()
    featured_courses = (
        Course.objects.filter(course_expiry_date__gte=today)
        .annotate(class_count=Count("classes"))
        .order_by("-class_count", "course_name")[:3]
    )
    accepting_statuses = [
        "RECRUITING",
        "OPEN_AVAILABLE",
        "READY_FOR_CONFIRMATION",
        "SENDING_CONFIRMATIONS",
    ]
    upcoming_classes = (
        CourseClass.objects.select_related("course", "school")
        .filter(
            class_status__in=accepting_statuses,
            reg_expiry_date__gte=today,
        )
        .order_by("class_start_date")[:6]
    )
    announcements = Announcement.objects.filter(is_active=True)[:4]
    categories = list(
        Course.objects.filter(course_expiry_date__gte=today)
        .exclude(category="")
        .values("category")
        .annotate(class_count=Count("classes"))
        .order_by("-class_count", "category")
        .values_list("category", flat=True)[:3]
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
    show_all_classes = request.GET.get("show_all_classes") == "1"
    courses = Course.objects.none()
    classes = CourseClass.objects.none()
    if show_all_classes:
        classes = (
            CourseClass.objects.select_related("course", "school")
            .filter(class_status__in=PUBLIC_CLASS_STATUSES)
            .order_by("class_start_date")
        )
    elif query:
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
            "show_all_classes": show_all_classes,
        },
    )


def how_it_works(request):
    return render(request, "pages/how_it_works.html")


def contact(request):
    return render(request, "pages/contact.html")


def news_detail(request, announcement_id):
    announcement = get_object_or_404(Announcement, pk=announcement_id, is_active=True)
    return render(
        request,
        "pages/news_detail.html",
        {"announcement": announcement},
    )
