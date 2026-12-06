from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User

from .models import Roadmap

PASSWORD = "Str0ng-Test-Passw0rd"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class FollowRoadmapTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "maria", "maria@example.com", PASSWORD
        )
        cls.roadmap = Roadmap.objects.create(
            title="Django Basics",
            description="Learn the Django fundamentals.",
        )
        cls.url = reverse("roadmaps:follow", args=[cls.roadmap.pk])
        cls.detail_url = reverse("roadmaps:detail", args=[cls.roadmap.pk])

    def test_anonymous_visitor_is_sent_to_login_and_nobody_follows(self):
        response = self.client.post(self.url)

        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={self.url}"
        )
        self.assertFalse(self.roadmap.followers.exists())

    def test_posting_follows_and_posting_again_unfollows(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, follow=True)

        self.assertRedirects(response, self.detail_url)
        self.assertContains(response, "You are now following Django Basics.")
        self.assertIn(self.user, self.roadmap.followers.all())

        response = self.client.post(self.url, follow=True)

        self.assertContains(response, "You stopped following Django Basics.")
        self.assertFalse(self.roadmap.followers.exists())


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class RoadmapOwnershipTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            "maria", "maria@example.com", PASSWORD
        )
        cls.stranger = User.objects.create_user(
            "ivan", "ivan@example.com", PASSWORD
        )
        cls.roadmap = Roadmap.objects.create(
            title="Django Basics",
            description="Learn the Django fundamentals.",
            owner=cls.owner,
        )
        cls.edit_url = reverse("roadmaps:edit", args=[cls.roadmap.pk])
        cls.delete_url = reverse("roadmaps:delete", args=[cls.roadmap.pk])
        cls.detail_url = reverse("roadmaps:detail", args=[cls.roadmap.pk])
        cls.data = {
            "title": "Changed title",
            "description": "A completely new description.",
            "difficulty": Roadmap.Difficulty.ADVANCED,
        }

    def test_creating_a_roadmap_makes_the_user_its_owner(self):
        self.client.force_login(self.owner)

        self.client.post(
            reverse("roadmaps:create"),
            {**self.data, "owner": self.stranger.pk},
        )

        self.assertEqual(
            Roadmap.objects.get(title="Changed title").owner, self.owner
        )

    def test_a_stranger_cannot_edit_or_delete_the_roadmap(self):
        self.client.force_login(self.stranger)

        self.assertEqual(self.client.get(self.edit_url).status_code, 403)
        self.assertEqual(
            self.client.post(self.edit_url, self.data).status_code, 403
        )
        self.assertEqual(self.client.post(self.delete_url).status_code, 403)

        self.roadmap.refresh_from_db()
        self.assertEqual(self.roadmap.title, "Django Basics")

    def test_the_owner_can_edit_and_delete_the_roadmap(self):
        self.client.force_login(self.owner)

        response = self.client.post(self.edit_url, self.data)

        self.assertRedirects(response, self.detail_url)
        self.roadmap.refresh_from_db()
        self.assertEqual(self.roadmap.title, "Changed title")

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, reverse("roadmaps:list"))
        self.assertFalse(Roadmap.objects.exists())

    def test_a_model_permission_allows_changing_but_not_deleting(self):
        self.stranger.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="roadmaps", codename="change_roadmap"
            )
        )
        self.client.force_login(self.stranger)

        self.assertEqual(self.client.get(self.edit_url).status_code, 200)
        self.assertEqual(self.client.post(self.delete_url).status_code, 403)
        self.assertTrue(Roadmap.objects.filter(pk=self.roadmap.pk).exists())
