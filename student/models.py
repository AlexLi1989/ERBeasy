import hashlib

from cryptography.fernet import Fernet
from django.conf import settings
from django.db import models


class Student(models.Model):
    class Sex(models.TextChoices):
        MALE = "M", "Male"
        FEMALE = "F", "Female"

    class EmploymentStatus(models.TextChoices):
        SELF_EMPLOYED = "SELF_EMPLOYED", "Self-employed"
        PART_TIME = "PART_TIME", "Part-time employed"
        FULL_TIME = "FULL_TIME", "Full-time employed"
        UNEMPLOYED_NON_ENGAGED = "UNEMPLOYED_NON_ENGAGED", "Unemployed / Non-engaged"

    class SalaryRange(models.TextChoices):
        LOW = "LOW", "Low"
        MIDDLE = "MIDDLE", "Middle"
        HIGH = "HIGH", "High"

    student_no = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    english_name = models.CharField(max_length=150)
    chinese_name = models.CharField(max_length=50, null=True, blank=True)
    hkid = models.CharField(max_length=255)
    hkid_hash = models.CharField(max_length=64, unique=True)
    sex = models.CharField(
        max_length=10,
        choices=Sex.choices,
    )
    mobile = models.CharField(max_length=20)
    residential_address = models.CharField(max_length=255)
    corresponding_address = models.CharField(max_length=255, null=True, blank=True)
    employment_status = models.CharField(
        max_length=30,
        choices=EmploymentStatus.choices,
        default=EmploymentStatus.UNEMPLOYED_NON_ENGAGED,
    )

    salary_range = models.CharField(
        max_length=20,
        choices=SalaryRange.choices,
        default=SalaryRange.MIDDLE,
    )

    @staticmethod
    def hash_hkid(raw_hkid):
        clean_hkid = raw_hkid.strip().upper()
        return hashlib.sha256(clean_hkid.encode("utf-8")).hexdigest()

    def set_hkid(self, raw_hkid):
        clean_hkid = raw_hkid.strip().upper()
        fernet = Fernet(settings.FERNET_KEY.encode("utf-8"))
        self.hkid = fernet.encrypt(clean_hkid.encode("utf-8")).decode("utf-8")
        self.hkid_hash = self.hash_hkid(clean_hkid)

    def get_hkid(self):
        if not self.hkid:
            return ""
        fernet = Fernet(settings.FERNET_KEY.encode("utf-8"))
        return fernet.decrypt(self.hkid.encode("utf-8")).decode("utf-8")

    def __str__(self):
        no = self.student_no or f"ID-{self.id}"
        return f"{no} - {self.english_name}"


class Registration(models.Model):
    class Choice(models.IntegerChoices):
        FIRST = 1, "1st Choice"
        SECOND = 2, "2nd Choice"

    class PaymentStatus(models.TextChoices):
        NOT_REQUIRED = "NOT_REQUIRED", "Not Required"
        UNPAID = "UNPAID", "Unpaid"
        FAILED = "FAILED", "Failed"
        PAID = "PAID", "Paid"

    class Status(models.TextChoices):
        PENDING_TEST = "PENDING_TEST", "Pending Test"
        TEST_FAILED = "TEST_FAILED", "Test Failed"
        PENDING = "PENDING", "Pending"
        OFFERED = "OFFERED", "Offered"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"
        DROPPED = "DROPPED", "Dropped"
        COMPLETED = "COMPLETED", "Completed"

    class TestStatus(models.TextChoices):
        NOT_APPLICABLE = "N/A", "N/A"
        PENDING_TEST = "PENDING_TEST", "Pending Test"
        PASSED = "PASSED", "Passed"
        FAILED = "FAILED", "Failed"

    registration_no = models.CharField(
        max_length=25, unique=True, null=True, blank=True
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="registrations",
    )
    course_class = models.ForeignKey(
        "courses.CourseClass",
        on_delete=models.PROTECT,
        related_name="registrations",
    )
    choice = models.IntegerField(choices=Choice.choices)
    email = models.EmailField(max_length=254)
    hkid = models.CharField(max_length=255)
    hkid_hash = models.CharField(max_length=64)
    class_student_no = models.CharField(
        max_length=20,
        null=True,
        blank=True,
    )
    test_status = models.CharField(
        max_length=20,
        choices=TestStatus.choices,
        default=TestStatus.PENDING_TEST,
    )
    course_fee = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0.00,
    )
    pay_amount = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0.00,
    )
    pay_by = models.CharField(max_length=50, null=True, blank=True)
    payment_date = models.DateTimeField(null=True, blank=True)
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.NOT_REQUIRED,
    )
    registration_date = models.DateTimeField(auto_now_add=True)
    class_offered_at = models.DateTimeField(null=True, blank=True)
    offer_expires_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    dropped_reason = models.TextField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["hkid_hash", "course_class"],
                name="unique_hkid_course_class_registration",
            )
        ]
        indexes = [
            models.Index(fields=["course_class", "status"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["hkid_hash", "status"]),
            models.Index(fields=["email", "status"]),
            models.Index(fields=["status", "offer_expires_at"]),
        ]
        ordering = ["choice", "registration_date"]

    def set_hkid(self, raw_hkid):
        clean_hkid = raw_hkid.strip().upper()
        fernet = Fernet(settings.FERNET_KEY.encode("utf-8"))
        self.hkid = fernet.encrypt(clean_hkid.encode("utf-8")).decode("utf-8")
        self.hkid_hash = Student.hash_hkid(clean_hkid)

    def get_hkid(self):
        if not self.hkid:
            return ""
        fernet = Fernet(settings.FERNET_KEY.encode("utf-8"))
        return fernet.decrypt(self.hkid.encode("utf-8")).decode("utf-8")

    def __str__(self):
        return f"{self.registration_no} - {self.email} ({self.status})"


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"Notification to {self.recipient} - {'Read' if self.is_read else 'Unread'}"
        )
