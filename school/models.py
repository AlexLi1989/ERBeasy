from django.core.validators import MinLengthValidator
from django.db import models


class School(models.Model):
    school_code = models.CharField(
        max_length=4,
        primary_key=True,
        validators=[MinLengthValidator(4)],
    )
    school_name = models.CharField(max_length=200, unique=True)
    phone_no = models.CharField(max_length=20)
    school_address = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if self.school_code:
            self.school_code = self.school_code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.school_code} - {self.school_name}"
