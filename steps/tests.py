from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from roadmaps.models import Roadmap

from .forms import StepForm
from .models import Step

PASSWORD = "Str0ng-Test-Passw0rd"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class StepOwnershipTests(TestCase):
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
        cls.step = Step.objects.create(
            roadmap=cls.roadmap,
            title="Learn models",
            description="Read about Django models.",
        )
        cls.data = {
            "roadmap": cls.roadmap.pk,
            "title": "Learn views",
            "description": "Read about class-based views.",
            "position": 2,
        }

    def test_the_owner_can_add_a_step_to_their_roadmap(self):
        self.client.force_login(self.owner)

        response = self.client.post(reverse("steps:create"), self.data)

        self.assertRedirects(
            response, reverse("roadmaps:detail", args=[self.roadmap.pk])
        )
        self.assertTrue(Step.objects.filter(title="Learn views").exists())

    def test_a_step_cannot_be_added_to_someone_elses_roadmap(self):
        self.client.force_login(self.stranger)

        response = self.client.post(reverse("steps:create"), self.data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("roadmap", response.context["form"].errors)
        self.assertFalse(Step.objects.filter(title="Learn views").exists())

    def test_a_stranger_cannot_edit_or_delete_the_step(self):
        self.client.force_login(self.stranger)

        edit_url = reverse("steps:edit", args=[self.step.pk])
        delete_url = reverse("steps:delete", args=[self.step.pk])

        self.assertEqual(self.client.get(edit_url).status_code, 403)
        self.assertEqual(self.client.post(delete_url).status_code, 403)
        self.assertTrue(Step.objects.filter(pk=self.step.pk).exists())


class StepFormTests(TestCase):
    def test_extra_spaces_in_the_title_are_collapsed(self):
        roadmap = Roadmap.objects.create(
            title="Django Basics",
            description="Learn the Django fundamentals.",
        )
        form = StepForm(
            data={
                "roadmap": roadmap.pk,
                "title": "  Learn    Django   models ",
                "description": "Read about Django models.",
                "position": 1,
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["title"], "Learn Django models")
