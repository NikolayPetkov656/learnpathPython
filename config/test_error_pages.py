from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.views.defaults import server_error

from accounts.models import User
from roadmaps.models import Roadmap

PASSWORD = "Str0ng-Test-Passw0rd"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class ErrorPageTests(TestCase):
    def test_unknown_address_shows_the_custom_404_page(self):
        response = self.client.get("/there-is-no-such-page/")

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")

    def test_forbidden_action_shows_the_custom_403_page(self):
        owner = User.objects.create_user("maria", "maria@example.com", PASSWORD)
        stranger = User.objects.create_user("ivan", "ivan@example.com", PASSWORD)
        roadmap = Roadmap.objects.create(
            title="Django Basics",
            description="Learn the Django fundamentals.",
            owner=owner,
        )
        self.client.force_login(stranger)

        response = self.client.get(reverse("roadmaps:edit", args=[roadmap.pk]))

        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403.html")
        self.assertContains(
            response, "You do not have access to this page", status_code=403
        )

    def test_server_error_page_renders_without_a_request_context(self):
        response = server_error(RequestFactory().get("/"))

        self.assertEqual(response.status_code, 500)
        self.assertIn(b"Something went wrong on our side", response.content)
        self.assertIn(b"LearnPath", response.content)
