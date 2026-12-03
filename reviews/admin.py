from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["roadmap", "author", "rating", "created_at"]
    list_filter = ["rating"]
    search_fields = ["roadmap__title", "author__username", "comment"]
