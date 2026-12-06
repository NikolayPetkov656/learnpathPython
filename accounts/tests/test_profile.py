from unittest import mock

from django.test import TestCase
from django.urls import reverse

from accounts.forms import ProfileForm
from accounts.models import Profile, User

from .helpers import build_png_upload


def create_user(username="maria", **extra):
    return User.objects.create_user(
        username, email=f"{username}@example.com", **extra
    )


class ProfileModelTests(TestCase):
    def test_profile_is_created_for_every_new_user(self):
        user = create_user()
        admin = User.objects.create_superuser(
            "admin", email="admin@example.com", password="irrelevant"
        )

        self.assertEqual(user.profile.user, user)
        self.assertTrue(Profile.objects.filter(user=admin).exists())


class ProfileFormTests(TestCase):
    def setUp(self):
        self.user = create_user(first_name="Maria")
        self.profile = self.user.profile

    def build_data(self, **overrides):
        data = {
            "first_name": "Maria",
            "last_name": "Ivanova",
            "learning_goal": "Become a backend developer",
            "bio": "I love learning.",
        }
        data.update(overrides)

        return data

    def test_tampered_username_is_ignored(self):
        form = ProfileForm(
            data=self.build_data(username="hacker"), instance=self.profile
        )

        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.user.refresh_from_db()

        self.assertEqual(self.user.username, "maria")

    def test_oversized_avatar_is_rejected(self):
        with mock.patch("accounts.validators.MAX_AVATAR_SIZE_BYTES", 10):
            form = ProfileForm(
                data=self.build_data(),
                files={"avatar": build_png_upload()},
                instance=self.profile,
            )

            self.assertFalse(form.is_valid())
            self.assertEqual(
                form.errors["avatar"],
                ["The avatar must not be larger than 2 MB."],
            )


class ProfileViewTests(TestCase):
    def setUp(self):
        self.edit_url = reverse("accounts:profile-edit")

    def test_editing_requires_login(self):
        response = self.client.get(self.edit_url)

        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={self.edit_url}"
        )
