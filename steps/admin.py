from django.contrib import admin

from .models import Step


@admin.register(Step)
class StepAdmin(admin.ModelAdmin):
    list_display = ["title", "roadmap", "position", "is_completed"]
    list_filter = ["is_completed"]
    search_fields = ["title", "roadmap__title"]
