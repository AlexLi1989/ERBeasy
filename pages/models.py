from django.conf import settings
from django.db import models

from school.models import validate_image_size


class Announcement(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    published_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="announcements",
    )
    main_image = models.ImageField(
        upload_to="ERBeasy/announcements/",
        default="ERBeasy/announcement-default.png",
        validators=[validate_image_size],
        blank=True,
        null=True,
    )

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title
