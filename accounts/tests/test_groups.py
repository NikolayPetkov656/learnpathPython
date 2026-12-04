from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from resources.models import Resource
from reviews.models import Review
from roadmaps.models import Roadmap
from steps.models import Step

PASSWORD = "Str0ng-Test-Passw0rd"


def codenames(group_name):
    return set(
        Group.objects.get(name=group_name).permissions.values_list(
            "codename", flat=True
        )
    )


class GroupDefinitionTests(TestCase):
    def test_both_groups_exist_with_different_permissions(self):
        moderators = codenames("Moderators")
        editors = codenames("Content Editors")

        self.assertTrue(moderators)
        self.assertTrue(editors)
        self.assertNotEqual(moderators, editors)
        self.assertFalse({name for name in moderators if "change_" in name})
        self.assertFalse({name for name in editors if "delete_" in name})


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class GroupBehaviourTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            "maria", "maria@example.com", PASSWORD
        )
        cls.moderator = User.objects.create_user(
            "mod", "mod@example.com", PASSWORD, is_staff=True
        )
        cls.moderator.groups.add(Group.objects.get(name="Moderators"))
        cls.editor = User.objects.create_user(
            "editor", "editor@example.com", PASSWORD
        )
        cls.editor.groups.add(Group.objects.get(name="Content Editors"))
        cls.roadmap = Roadmap.objects.create(
            title="Django Basics",
            description="Learn the Django fundamentals.",
            owner=cls.author,
        )
        cls.step = Step.objects.create(
            roadmap=cls.roadmap,
            title="Learn models",
            description="Read about Django models.",
        )
        cls.resource = Resource.objects.create(
            title="Django docs",
            url="https://docs.djangoproject.com/",
            owner=cls.author,
        )
        cls.review = Review.objects.create(
            roadmap=cls.roadmap,
            author=cls.author,
            rating=Review.Rating.GOOD,
            comment="A clear and useful roadmap.",
        )

    def test_a_moderator_can_delete_but_not_edit_other_peoples_content(self):
        self.client.force_login(self.moderator)

        edit_url = reverse("roadmaps:edit", args=[self.roadmap.pk])
        self.assertEqual(self.client.get(edit_url).status_code, 403)

        response = self.client.post(
            reverse("reviews:delete", args=[self.review.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Review.objects.exists())

        response = self.client.post(
            reverse("roadmaps:delete", args=[self.roadmap.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Roadmap.objects.exists())

    def test_a_content_editor_can_edit_but_not_delete(self):
        self.client.force_login(self.editor)

        for name, obj in [
            ("roadmaps", self.roadmap),
            ("steps", self.step),
            ("resources", self.resource),
        ]:
            with self.subTest(name=name):
                url = reverse(f"{name}:edit", args=[obj.pk])
                self.assertEqual(self.client.get(url).status_code, 200)

        for name, obj in [
            ("roadmaps", self.roadmap),
            ("steps", self.step),
            ("resources", self.resource),
            ("reviews", self.review),
        ]:
            with self.subTest(name=name, action="delete"):
                url = reverse(f"{name}:delete", args=[obj.pk])
                self.assertEqual(self.client.post(url).status_code, 403)

        self.assertTrue(Roadmap.objects.exists())
        self.assertTrue(Review.objects.exists())

    def test_the_admin_shows_models_only_to_staff_with_permissions(self):
        url = reverse("admin:roadmaps_roadmap_changelist")
        plain_staff = User.objects.create_user(
            "plain", "plain@example.com", PASSWORD, is_staff=True
        )

        self.client.force_login(self.moderator)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(plain_staff)
        self.assertEqual(self.client.get(url).status_code, 403)
