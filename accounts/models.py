import uuid
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import FileExtensionValidator
from django.db import models


def avatar_upload_path(instance, filename):
    extension = Path(filename).suffix.lower()

    return f"avatars/user_{instance.user_id}/{uuid.uuid4().hex}{extension}"


class User(AbstractUser):
    email = models.EmailField(
        "email address",
        unique=True,
        error_messages={
            "unique": "An account with this email address already exists.",
        },
    )

    def normalize_email_address(self):
        self.email = self.email.strip().lower()

    def clean(self):
        super().clean()
        self.normalize_email_address()

    def save(self, *args, **kwargs):
        self.normalize_email_address()
        super().save(*args, **kwargs)


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    avatar = models.ImageField(
        upload_to=avatar_upload_path,
        blank=True,
        validators=[
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
        ],
        help_text="Use a JPG, PNG or WebP image up to 2 MB.",
    )
    bio = models.TextField(
        max_length=500,
        blank=True,
        help_text="Tell other learners a little about yourself.",
    )
    learning_goal = models.CharField(
        max_length=150,
        blank=True,
        help_text="What are you currently working towards?",
    )

    def __str__(self):
        return f"Profile of {self.user.username}"


class OwnedModel(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)ss",
    )

    class Meta:
        abstract = True

    def is_owned_by(self, user):
        return user.is_authenticated and self.owner_id == user.pk
