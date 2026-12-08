from django.contrib import admin

from .models import Announcement


class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "is_active", "published_at")
    list_select_related = ("author",)
    list_filter = ("is_active", "published_at")
    search_fields = ("title", "content")
    readonly_fields = ("published_at",)


admin.site.register(Announcement, AnnouncementAdmin)
