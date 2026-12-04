from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User

from .models import Resource

PASSWORD = "Str0ng-Test-Passw0rd"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class ResourceOwnershipTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            "maria", "maria@example.com", PASSWORD
        )
        cls.stranger = User.objects.create_user(
            "ivan", "ivan@example.com", PASSWORD
        )
        cls.resource = Resource.objects.create(
            title="Django docs",
            url="https://docs.djangoproject.com/",
            owner=cls.owner,
        )
        cls.data = {
            "title": "Changed docs",
            "url": "https://example.com/",
            "resource_type": Resource.ResourceType.VIDEO,
        }

    def test_creating_a_resource_makes_the_user_its_owner(self):
        self.client.force_login(self.owner)

        self.client.post(reverse("resources:create"), self.data)

        self.assertEqual(
            Resource.objects.get(title="Changed docs").owner, self.owner
        )

    def test_only_the_owner_can_change_or_delete_the_resource(self):
        edit_url = reverse("resources:edit", args=[self.resource.pk])
        delete_url = reverse("resources:delete", args=[self.resource.pk])
        self.client.force_login(self.stranger)

        self.assertEqual(
            self.client.post(edit_url, self.data).status_code, 403
        )
        self.assertEqual(self.client.post(delete_url).status_code, 403)
        self.resource.refresh_from_db()
        self.assertEqual(self.resource.title, "Django docs")

        self.client.force_login(self.owner)

        self.assertEqual(self.client.post(edit_url, self.data).status_code, 302)
        self.resource.refresh_from_db()
        self.assertEqual(self.resource.title, "Changed docs")
