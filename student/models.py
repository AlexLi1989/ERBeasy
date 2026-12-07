import hashlib

from cryptography.fernet import Fernet
from django.conf import settings
from django.db import models
from django.utils import timezone


# student model
class Student(models.Model):
    class SalaryRange(models.TextChoices):
        LOW = "LOW", "Low"
        MIDDLE = "MIDDLE", "Middle"
        HIGH = "HIGH", "High"

    student_no = models.AutoField(primary_key=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    english_name = models.CharField(max_length=150)
    chinese_name = models.CharField(max_length=50, null=True, blank=True)
    hkid = models.CharField(max_length=255)
    hkid_hash = models.CharField(max_length=64, unique=True)
    mobile = models.CharField(max_length=20)
    residential_address = models.CharField(max_length=255)
    corresponding_address = models.CharField(max_length=255, null=True, blank=True)
    education = models.CharField(max_length=50)
    salary_range = models.CharField(
        max_length=20,
        choices=SalaryRange.choices,
        default=SalaryRange.MIDDLE,
    )
    effective_date = models.DateField(default=timezone.localdate)
    expiry_date = models.DateField(null=True, blank=True)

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
        return f"{self.student_no} - {self.english_name}"


# registration model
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
        TEST_FAILED = "TEST_FAILED", "Test Failed"
        PENDING_PAYMENT = "PENDING_PAYMENT", "Pending Payment"
        PENDING = "PENDING", "Pending"
        OFFERED = "OFFERED", "Offered"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"
        DROPPED = "DROPPED", "Dropped"
        COMPLETED = "COMPLETED", "Completed"

    registration_no = models.AutoField(primary_key=True)
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="registrations",
    )
    course_class = models.ForeignKey(
        "courses.CourseClass",
        on_delete=models.PROTECT,
        related_name="registrations",
    )
    choice = models.IntegerField(choices=Choice.choices)
    class_student_no = models.CharField(
        max_length=20,
        null=True,
        blank=True,
    )
    test_passed = models.BooleanField(default=False)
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
    grade = models.CharField(max_length=10, null=True, blank=True)
    registration_date = models.DateTimeField(auto_now_add=True)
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
                fields=["student", "course_class"],
                name="unique_student_course_class_registration",
            )
        ]
        indexes = [
            models.Index(fields=["course_class", "status"]),
            models.Index(fields=["student", "status"]),
            models.Index(fields=["status", "offer_expires_at"]),
        ]
        ordering = ["choice", "registration_date"]

    def __str__(self):
        return f"Reg #{self.registration_no} - {self.student} ({self.status})"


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
