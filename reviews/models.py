from django.conf import settings
from django.core.validators import MinLengthValidator
from django.db import models


class Review(models.Model):
    class Rating(models.IntegerChoices):
        POOR = 1, "1 - Poor"
        FAIR = 2, "2 - Fair"
        GOOD = 3, "3 - Good"
        VERY_GOOD = 4, "4 - Very good"
        EXCELLENT = 5, "5 - Excellent"

    roadmap = models.ForeignKey(
        "roadmaps.Roadmap",
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    rating = models.PositiveSmallIntegerField(choices=Rating.choices)
    comment = models.TextField(
        validators=[
            MinLengthValidator(
                10,
                message="Write your review using at least 10 characters.",
            )
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["roadmap", "author"],
                name="unique_review_per_author_and_roadmap",
            ),
        ]

    def __str__(self):
        return f"{self.author} on {self.roadmap}: {self.rating}/5"

    def is_owned_by(self, user):
        return user.is_authenticated and self.author_id == user.pk
