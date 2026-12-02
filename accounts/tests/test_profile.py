import importlib
import tempfile
from types import SimpleNamespace
from unittest import mock

from django.apps import apps
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from accounts.forms import ProfileForm
from accounts.models import Profile, User, avatar_upload_path
from accounts.validators import MAX_AVATAR_SIZE_BYTES, validate_avatar_size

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

    def test_saving_a_user_again_does_not_create_another_profile(self):
        user = create_user()

        user.first_name = "Maria"
        user.save()

        self.assertEqual(Profile.objects.filter(user=user).count(), 1)

    def test_deleting_the_user_deletes_the_profile(self):
        user = create_user()

        user.delete()

        self.assertFalse(Profile.objects.exists())

    def test_avatar_path_uses_the_user_id_and_keeps_the_extension(self):
        user = create_user()

        path = avatar_upload_path(user.profile, "My Photo.PNG")

        self.assertTrue(path.startswith(f"avatars/user_{user.pk}/"))
        self.assertTrue(path.endswith(".png"))
        self.assertNotIn("My Photo", path)

    def test_data_migration_creates_profiles_for_existing_users(self):
        user = create_user()
        user.profile.delete()
        migration = importlib.import_module(
            "accounts.migrations.0003_create_missing_profiles"
        )
        migration.create_missing_profiles(apps, None)

        self.assertTrue(Profile.objects.filter(user=user).exists())


class AvatarValidatorTests(SimpleTestCase):
    def test_file_at_the_limit_is_accepted(self):
        validate_avatar_size(SimpleNamespace(size=MAX_AVATAR_SIZE_BYTES))

    def test_file_over_the_limit_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_avatar_size(
                SimpleNamespace(size=MAX_AVATAR_SIZE_BYTES + 1)
            )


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

    def test_username_is_shown_but_disabled(self):
        form = ProfileForm(instance=self.profile)

        self.assertTrue(form.fields["username"].disabled)
        self.assertEqual(form.initial["username"], "maria")

    def test_tampered_username_is_ignored(self):
        form = ProfileForm(
            data=self.build_data(username="hacker"), instance=self.profile
        )

        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.user.refresh_from_db()

        self.assertEqual(self.user.username, "maria")

    def test_saving_updates_the_user_names_and_the_profile(self):
        form = ProfileForm(data=self.build_data(), instance=self.profile)

        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.user.refresh_from_db()
        self.profile.refresh_from_db()

        self.assertEqual(self.user.last_name, "Ivanova")
        self.assertEqual(self.profile.learning_goal, "Become a backend developer")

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

    def test_file_that_is_not_an_image_is_rejected(self):
        upload = SimpleUploadedFile(
            "avatar.png", b"not an image", content_type="image/png"
        )

        form = ProfileForm(
            data=self.build_data(),
            files={"avatar": upload},
            instance=self.profile,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("avatar", form.errors)


class ProfileViewTests(TestCase):
    def setUp(self):
        self.user = create_user(first_name="Maria", last_name="Ivanova")
        self.detail_url = reverse(
            "accounts:profile-detail", kwargs={"username": "maria"}
        )
        self.edit_url = reverse("accounts:profile-edit")

    def test_profile_page_is_public(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Maria Ivanova")
        self.assertContains(response, "@maria")
        self.assertNotContains(response, self.edit_url)

    def test_owner_sees_the_edit_button_on_their_own_profile(self):
        self.client.force_login(self.user)

        response = self.client.get(self.detail_url)

        self.assertContains(response, self.edit_url)

    def test_unknown_profile_returns_404(self):
        response = self.client.get(
            reverse("accounts:profile-detail", kwargs={"username": "nobody"})
        )

        self.assertEqual(response.status_code, 404)

    def test_editing_requires_login(self):
        response = self.client.get(self.edit_url)

        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={self.edit_url}"
        )

    def test_profile_can_be_edited(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.edit_url,
            {
                "first_name": "Maria",
                "last_name": "Petrova",
                "learning_goal": "Learn Django",
                "bio": "Hello there",
            },
            follow=True,
        )

        self.user.refresh_from_db()

        self.assertRedirects(response, self.detail_url)
        self.assertContains(response, "Your profile has been updated.")
        self.assertEqual(self.user.last_name, "Petrova")
        self.assertEqual(self.user.profile.bio, "Hello there")

    def test_avatar_is_stored_under_the_users_folder(self):
        self.client.force_login(self.user)

        with tempfile.TemporaryDirectory(
            ignore_cleanup_errors=True
        ) as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                self.edit_url,
                {
                    "first_name": "Maria",
                    "last_name": "Ivanova",
                    "learning_goal": "",
                    "bio": "",
                    "avatar": build_png_upload(),
                },
            )

            self.user.profile.refresh_from_db()
            avatar_name = self.user.profile.avatar.name

        self.assertRedirects(response, self.detail_url)
        self.assertTrue(avatar_name.startswith(f"avatars/user_{self.user.pk}/"))
        self.assertTrue(avatar_name.endswith(".png"))

    def test_logged_in_navigation_links_to_the_profile_pages(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("home"))

        self.assertContains(response, self.detail_url)
        self.assertContains(response, self.edit_url)


class ProfileAdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            "admin", email="admin@example.com", password="irrelevant"
        )
        self.client.force_login(self.admin)

    def test_profile_is_editable_on_the_change_page_only(self):
        change_page = self.client.get(
            reverse("admin:accounts_user_change", args=[self.admin.pk])
        )
        add_page = self.client.get(reverse("admin:accounts_user_add"))

        self.assertContains(change_page, "profile-0-learning_goal")
        self.assertNotContains(add_page, "profile-0-learning_goal")
