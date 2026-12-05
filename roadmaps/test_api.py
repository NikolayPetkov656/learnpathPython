from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from steps.models import Step

from .models import Roadmap

PASSWORD = "Str0ng-Test-Passw0rd"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class RoadmapApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            "maria", "maria@example.com", PASSWORD
        )
        cls.stranger = User.objects.create_user(
            "ivan", "ivan@example.com", PASSWORD
        )
        cls.moderator = User.objects.create_user(
            "mod", "mod@example.com", PASSWORD
        )
        cls.moderator.groups.add(Group.objects.get(name="Moderators"))
        cls.roadmap = Roadmap.objects.create(
            title="Django Basics",
            description="Learn the Django fundamentals.",
            owner=cls.author,
        )
        Step.objects.create(
            roadmap=cls.roadmap,
            title="Install Django",
            description="Create a virtual environment first.",
            position=1,
            is_completed=True,
        )
        Step.objects.create(
            roadmap=cls.roadmap,
            title="Write a view",
            description="Return a simple response.",
            position=2,
        )
        cls.list_url = reverse("roadmap-list")
        cls.detail_url = reverse("roadmap-detail", args=[cls.roadmap.pk])

    def test_anonymous_visitor_can_read_list_and_detail_with_steps(self):
        listing = self.client.get(self.list_url)

        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()["count"], 1)

        data = self.client.get(self.detail_url).json()

        self.assertEqual(data["title"], "Django Basics")
        self.assertEqual(data["owner"], "maria")
        self.assertEqual(data["progress_percentage"], 50)
        self.assertEqual(
            [step["title"] for step in data["steps"]],
            ["Install Django", "Write a view"],
        )

    def test_roadmap_without_an_owner_shows_a_null_owner(self):
        orphan = Roadmap.objects.create(
            title="Orphan Path",
            description="Created before ownership existed.",
        )

        data = self.client.get(
            reverse("roadmap-detail", args=[orphan.pk])
        ).json()

        self.assertIn("owner", data)
        self.assertIsNone(data["owner"])

    def test_anonymous_visitor_cannot_write(self):
        payload = {"title": "Sneaky", "description": "Anonymous roadmap."}

        self.assertEqual(
            self.client.post(self.list_url, payload).status_code, 403
        )
        self.assertEqual(self.client.delete(self.detail_url).status_code, 403)
        self.assertEqual(Roadmap.objects.count(), 1)

    def test_logged_in_user_creates_roadmap_and_becomes_owner(self):
        self.client.force_login(self.stranger)

        response = self.client.post(
            self.list_url,
            {
                "title": "Python Testing",
                "description": "Learn how to test code.",
                "difficulty": "advanced",
                "owner": "maria",
            },
        )

        self.assertEqual(response.status_code, 201)

        created = Roadmap.objects.get(title="Python Testing")

        self.assertEqual(created.owner, self.stranger)
        self.assertEqual(created.difficulty, "advanced")

    def test_model_validation_rules_apply_to_api_input(self):
        self.client.force_login(self.author)

        response = self.client.post(
            self.list_url, {"title": "ab", "description": "short"}
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("title", response.json())
        self.assertIn("description", response.json())

    def test_only_owner_can_change_a_roadmap(self):
        self.client.force_login(self.stranger)

        response = self.client.patch(
            self.detail_url,
            {"title": "Hijacked"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.author)

        response = self.client.patch(
            self.detail_url,
            {"title": "Django Essentials"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.roadmap.refresh_from_db()
        self.assertEqual(self.roadmap.title, "Django Essentials")

    def test_delete_follows_the_same_rules_as_the_website(self):
        self.client.force_login(self.stranger)

        self.assertEqual(self.client.delete(self.detail_url).status_code, 403)
        self.assertTrue(Roadmap.objects.filter(pk=self.roadmap.pk).exists())

        self.client.force_login(self.moderator)

        response = self.client.patch(
            self.detail_url,
            {"title": "Edited"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.delete(self.detail_url).status_code, 204)
        self.assertFalse(Roadmap.objects.filter(pk=self.roadmap.pk).exists())
