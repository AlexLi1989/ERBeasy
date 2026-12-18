from django.core.exceptions import ValidationError
from django.core.validators import MinLengthValidator
from django.db import models


def validate_image_size(image):
    max_size = 5 * 1024 * 1024
    if image and image.size > max_size:
        raise ValidationError("Image file size cannot exceed 5MB.")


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
    main_image = models.ImageField(
        upload_to="ERBeasy/schools/main/",
        default="ERBeasy/school-default.png",
        validators=[validate_image_size],
        blank=True,
        null=True,
    )
    gallery_image_1 = models.ImageField(
        upload_to="ERBeasy/schools/gallery/",
        validators=[validate_image_size],
        blank=True,
        null=True,
    )
    gallery_image_2 = models.ImageField(
        upload_to="ERBeasy/schools/gallery/",
        validators=[validate_image_size],
        blank=True,
        null=True,
    )
    gallery_image_3 = models.ImageField(
        upload_to="ERBeasy/schools/gallery/",
        validators=[validate_image_size],
        blank=True,
        null=True,
    )
    gallery_image_4 = models.ImageField(
        upload_to="ERBeasy/schools/gallery/",
        validators=[validate_image_size],
        blank=True,
        null=True,
    )
    gallery_image_5 = models.ImageField(
        upload_to="ERBeasy/schools/gallery/",
        validators=[validate_image_size],
        blank=True,
        null=True,
    )
    gallery_image_6 = models.ImageField(
        upload_to="ERBeasy/schools/gallery/",
        validators=[validate_image_size],
        blank=True,
        null=True,
    )

    @property
    def gallery_images(self):
        images = [
            self.gallery_image_1,
            self.gallery_image_2,
            self.gallery_image_3,
            self.gallery_image_4,
            self.gallery_image_5,
            self.gallery_image_6,
        ]
        return [img for img in images if img]

    def save(self, *args, **kwargs):
        if self.school_code:
            self.school_code = self.school_code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.school_code} - {self.school_name}"
