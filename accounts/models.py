from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        extra_fields.setdefault("effective_date", timezone.localdate())
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("user_type", User.UserType.ADMIN)
        extra_fields.setdefault("user_name", "Administrator")
        extra_fields.setdefault("contact_no", "00000000")
        extra_fields.setdefault("effective_date", timezone.localdate())

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    class UserType(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        SCHOOL_REP = "SCHOOL_REP", "School Representative"
        STUDENT = "STUDENT", "Student"

    username = None
    first_name = None
    last_name = None

    email = models.EmailField(max_length=254, unique=True)
    user_type = models.CharField(
        max_length=20,
        choices=UserType.choices,
        default=UserType.STUDENT,
    )
    user_name = models.CharField(max_length=150)
    user_post = models.CharField(max_length=100, null=True, blank=True)
    user_rank = models.CharField(max_length=50, null=True, blank=True)
    contact_no = models.CharField(max_length=20)
    must_change_password = models.BooleanField(default=False)
    effective_date = models.DateField(default=timezone.localdate)
    expiry_date = models.DateField(null=True, blank=True)
    school = models.ForeignKey(
        "school.School",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    saved_classes = models.ManyToManyField(
        "courses.CourseClass",
        blank=True,
        related_name="saved_by_users",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    def clean(self):
        super().clean()
        if self.user_type == self.UserType.SCHOOL_REP and not self.school:
            raise ValidationError({"school": "School rep must connect to a school"})

    def __str__(self):
        return f"{self.email} ({self.user_type})"
