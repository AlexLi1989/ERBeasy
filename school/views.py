from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from courses.models import CourseClass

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
    paginator = Paginator(schools.order_by("school_name"), 12)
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
