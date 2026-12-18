from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Course(models.Model):
    class StudyMode(models.TextChoices):
        FULL_TIME = "FULL_TIME", "全日制 (Full-time)"
        PART_TIME = "PART_TIME", "兼讀制 (Part-time)"
        ONLINE = "ONLINE", "線上學習 (Online)"

    course_code = models.CharField(
        max_length=10,
        primary_key=True,
    )
    course_name = models.CharField(max_length=200)
    course_description = models.TextField()
    no_of_hours = models.DecimalField(max_digits=5, decimal_places=1)
    category = models.CharField(max_length=100)
    course_type = models.CharField(max_length=100)
    study_mode = models.CharField(
        max_length=20,
        choices=StudyMode.choices,
        default=StudyMode.FULL_TIME,
    )
    course_fee = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0.00,
    )
    course_subsidize_fee = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0.00,
    )
    test_needed = models.BooleanField(default=True)
    course_effective_date = models.DateField()
    course_expiry_date = models.DateField(null=True, blank=True)

    def clean(self):
        super().clean()
        errors = {}

        if (
            self.course_fee is not None
            and self.course_subsidize_fee is not None
            and self.course_subsidize_fee > self.course_fee
        ):
            errors["course_subsidize_fee"] = (
                "Subsidized fee cannot exceed full course fee."
            )

        if (
            self.course_expiry_date is not None
            and self.course_effective_date is not None
            and self.course_expiry_date < self.course_effective_date
        ):
            errors["course_expiry_date"] = (
                "Course expiry date must be on or after effective date."
            )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.course_code:
            self.course_code = self.course_code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.course_code} - {self.course_name}"


class CourseClass(models.Model):
    class ClassStatus(models.TextChoices):
        PENDING_APPROVAL = "PENDING_APPROVAL", "Pending Approval"
        RECRUITING = "RECRUITING", "Recruiting"
        READY_FOR_CONFIRMATION = "READY_FOR_CONFIRMATION", "Ready for Confirmation"
        SENDING_CONFIRMATIONS = "SENDING_CONFIRMATIONS", "Sending Confirmations"
        OPEN_AVAILABLE = "OPEN_AVAILABLE", "Open (Available)"
        OPEN_FULL = "OPEN_FULL", "Open (Full)"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"

    class_code = models.CharField(
        max_length=12,
        unique=True,
        null=True,
        blank=True,
    )
    class_name = models.CharField(max_length=200)
    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="classes",
        db_column="course_code",
    )
    school = models.ForeignKey(
        "school.School",
        on_delete=models.PROTECT,
        related_name="classes",
        db_column="school_code",
    )
    teacher = models.CharField(max_length=100)
    min_students = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    max_students = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    class_start_date = models.DateField()
    class_end_date = models.DateField()
    reg_expiry_date = models.DateField()
    venue = models.CharField(max_length=255)
    class_status = models.CharField(
        max_length=30,
        choices=ClassStatus.choices,
        default=ClassStatus.PENDING_APPROVAL,
    )
    admin_remarks = models.TextField(null=True, blank=True)

    def clean(self):
        super().clean()
        errors = {}

        if (
            self.max_students is not None
            and self.min_students is not None
            and self.max_students < self.min_students
        ):
            errors["max_students"] = (
                "Max students must be greater than or equal to minimum students."
            )

        if (
            self.class_end_date is not None
            and self.class_start_date is not None
            and self.class_end_date < self.class_start_date
        ):
            errors["class_end_date"] = (
                "Class end date must be on or after class start date."
            )

        if (
            self.reg_expiry_date is not None
            and self.class_start_date is not None
            and self.reg_expiry_date > self.class_start_date
        ):
            errors["reg_expiry_date"] = (
                "Registration expiry date must be on or before class start date."
            )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.class_code:
            self.class_code = self.class_code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        code = self.class_code or "PENDING"
        return f"{code} - {self.class_name}"

    @property
    def public_status_label(self):
        if self.class_status in {"RECRUITING", "OPEN_AVAILABLE"}:
            return "Open for Application"
        elif self.class_status in {"READY_FOR_CONFIRMATION", "SENDING_CONFIRMATIONS"}:
            return "Processing Offers"
        elif self.class_status == "OPEN_FULL":
            return "Class Full"
        return "Closed"

    @property
    def public_status_badge_class(self):
        if self.class_status in {"RECRUITING", "OPEN_AVAILABLE"}:
            return "bg-success"
        elif self.class_status in {"READY_FOR_CONFIRMATION", "SENDING_CONFIRMATIONS"}:
            return "bg-warning text-dark"
        elif self.class_status == "OPEN_FULL":
            return "bg-primary"
        return "bg-secondary"
