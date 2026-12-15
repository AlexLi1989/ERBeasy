from datetime import timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.views import _redirect_by_role
from student.models import Registration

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


def test_hub(request):
    if request.user.is_authenticated and request.user.user_type != "STUDENT":
        return _redirect_by_role(request.user)
    fresh_ids = request.session.get("recent_registration_ids", [])
    # logged in user's registration
    if request.user.is_authenticated:
        registrations_with_test = Registration.objects.filter(
            user=request.user, status="PENDING_TEST"
        ).order_by("choice")
    # registration of un-logged in user redirected from apply confirm
    else:
        registrations_with_test = Registration.objects.filter(
            id__in=fresh_ids, status="PENDING_TEST"
        ).order_by("choice")
    if not registrations_with_test:
        messages.info(request, "You have no test pending!")
        if request.user.is_authenticated:
            return redirect("student:dashboard")
        return redirect("accounts:login")
    registrations_with_test = list(registrations_with_test)
    class_codes = [registration.class_code for registration in registrations_with_test]
    course_classes = CourseClass.objects.select_related("course", "school").filter(
        class_code__in=class_codes
    )
    class_dict = {
        course_class.class_code: course_class for course_class in course_classes
    }

    for registration in registrations_with_test:
        registration.course_class = class_dict.get(registration.class_code)

    context = {
        "registrations_with_test": registrations_with_test,
    }
    return render(request, "courses/test_hub.html", context)


def take_test(request, registration_id):
    fresh_ids = request.session.get("recent_registration_ids", [])
    registration = get_object_or_404(Registration, pk=registration_id)
    # check for logged in user or new user's ownership of test
    if not (
        (request.user.is_authenticated and registration.user == request.user)
        or (registration.id in fresh_ids)
    ):
        messages.error(request, "Error loading test, please login to retry again.")
        return redirect("accounts:login")
    # if test is done already
    if registration.status != "PENDING_TEST":
        messages.info(request, "The requested test has been completed.")
        return redirect("courses:test_hub")
    # get test questions from test server and insert them into context
    # to be enhanced in the future
    course_class = (
        CourseClass.objects.select_related("course", "school")
        .filter(class_code=registration.class_code)
        .first()
    )
    SAMPLE_TEST_QUESTIONS = [
        {
            "id": 1,
            "question": "What is 1 + 1?",
            "options": [
                ("A", "Apple"),
                ("B", "11"),
                ("C", "2"),
            ],
            "answer": "C",
        },
        {
            "id": 2,
            "question": "Where does the Sun rises?",
            "options": [
                ("A", "My heart"),
                ("B", "E = MC^2"),
                ("C", "East"),
            ],
            "answer": "C",
        },
        {
            "id": 3,
            "question": "What is our project name?",
            "options": [
                ("A", "Lord of the Ring"),
                ("B", "ERBeasy"),
                ("C", "Mirror"),
            ],
            "answer": "B",
        },
    ]
    # 3. 20 min test timer
    deadline_key = f"test_deadline_{registration.id}"
    now_timestamp = timezone.now().timestamp()
    deadline_timestamp = request.session.get(deadline_key)

    if deadline_timestamp is None:
        deadline_timestamp = (timezone.now() + timedelta(minutes=20)).timestamp()
        request.session[deadline_key] = deadline_timestamp

    remaining_seconds = int(deadline_timestamp - now_timestamp)
    # auto timeout together with POST submit
    if request.method == "POST" or remaining_seconds < -5:
        request.session.pop(deadline_key, None)  # clear timestamp
        if remaining_seconds < -5:
            is_passed = False
            timeout_exceeded = True
        else:
            timeout_exceeded = False
            score = sum(
                1
                for q in SAMPLE_TEST_QUESTIONS
                if request.POST.get(f"q_{q['id']}") == q["answer"]
            )
            total_questions = len(SAMPLE_TEST_QUESTIONS)
            is_passed = score >= (total_questions * 2 / 3)

        if is_passed:
            registration.test_status = "PASSED"
            registration.status = "PENDING"
            registration.save(update_fields=["test_status", "status"])
            messages.success(request, "Congratulations! You passed the test.")
        else:
            registration.test_status = "FAILED"
            registration.status = "TEST_FAILED"
            registration.dropped_reason = (
                "Test time limit (20 mins) exceeded."
                if timeout_exceeded
                else "Failed test."
            )
            registration.save(update_fields=["test_status", "status", "dropped_reason"])
            messages.error(
                request,
                "Time expired! You did not complete the test within 20 minutes."
                if timeout_exceeded
                else "Sorry, you failed the test.",
            )

        return redirect("courses:test_hub")

    else:
        context = {
            "registration": registration,
            "course_class": course_class,
            "sample_test_questions": SAMPLE_TEST_QUESTIONS,
            "remaining_seconds": max(0, remaining_seconds),
        }
        return render(request, "courses/test.html", context)
