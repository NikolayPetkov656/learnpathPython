from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class UserAdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            "admin", email="admin@example.com", password="Admin-Passw0rd"
        )
        self.client.force_login(self.admin)

    def test_user_can_be_added_with_an_email(self):
        response = self.client.post(
            reverse("admin:accounts_user_add"),
            {
                "username": "maria",
                "email": "Maria@Example.com",
                "usable_password": "true",
                "password1": "Str0ng-Passw0rd-1",
                "password2": "Str0ng-Passw0rd-1",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(User.objects.get(username="maria").email, "maria@example.com")
