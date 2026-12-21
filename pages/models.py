from django.conf import settings
from django.db import models
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

from school.models import validate_image_size

DEFAULT_ANNOUNCEMENT_IMAGE = "ERBeasy/announcement-default.png"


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
        default=DEFAULT_ANNOUNCEMENT_IMAGE,
        validators=[validate_image_size],
        blank=True,
        null=True,
    )

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title


@receiver(post_delete, sender=Announcement)
def delete_announcement_image_on_delete(sender, instance, **kwargs):
    if instance.main_image and instance.main_image.name != DEFAULT_ANNOUNCEMENT_IMAGE:
        instance.main_image.delete(save=False)


@receiver(pre_save, sender=Announcement)
def delete_old_announcement_image_on_update(sender, instance, **kwargs):
    if not instance.pk:
        return
    try:
        old_image = Announcement.objects.get(pk=instance.pk).main_image
    except Announcement.DoesNotExist:
        return
    new_image = instance.main_image
    if (
        old_image
        and old_image != new_image
        and old_image.name != DEFAULT_ANNOUNCEMENT_IMAGE
    ):
        old_image.delete(save=False)
