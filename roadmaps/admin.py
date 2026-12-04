from django.contrib import admin

from .models import Roadmap


@admin.register(Roadmap)
class RoadmapAdmin(admin.ModelAdmin):
    list_display = ["title", "difficulty", "owner", "created_at"]
    list_filter = ["difficulty"]
    search_fields = ["title", "description", "owner__username"]
