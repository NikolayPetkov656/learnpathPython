from django.contrib.auth import get_user
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User

PASSWORD = "Str0ng-Test-Passw0rd"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class RegisterViewTests(TestCase):
    def build_data(self, **overrides):
        data = {
            "username": "maria",
            "email": "maria@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        data.update(overrides)

        return data

    def test_page_is_available_to_anonymous_visitors(self):
        response = self.client.get(reverse("accounts:register"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/register.html")

    def test_registration_creates_the_user_and_logs_them_in(self):
        response = self.client.post(
            reverse("accounts:register"), self.build_data(), follow=True
        )

        user = User.objects.get(username="maria")

        self.assertRedirects(response, reverse("home"))
        self.assertEqual(get_user(self.client), user)
        self.assertContains(response, "Welcome to LearnPath, maria!")

    def test_invalid_registration_shows_errors_and_creates_nothing(self):
        response = self.client.post(
            reverse("accounts:register"),
            self.build_data(password2="different"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The two passwords do not match.")
        self.assertFalse(User.objects.exists())

    def test_logged_in_users_are_redirected_away(self):
        user = User.objects.create_user("maria", email="maria@example.com")
        self.client.force_login(user)

        response = self.client.get(reverse("accounts:register"))

        self.assertRedirects(response, reverse("home"))


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "maria", email="maria@example.com", password=PASSWORD
        )

    def test_valid_credentials_log_the_user_in(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "maria", "password": PASSWORD},
            follow=True,
        )

        self.assertRedirects(response, reverse("home"))
        self.assertEqual(get_user(self.client), self.user)
        self.assertContains(response, "Welcome back, maria!")

    def test_wrong_password_shows_an_error_and_does_not_log_in(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "maria", "password": "wrong"},
        )

        self.assertContains(
            response, "The username or password you entered is incorrect."
        )
        self.assertFalse(get_user(self.client).is_authenticated)

    def test_login_follows_a_safe_next_parameter(self):
        response = self.client.post(
            f"{reverse('accounts:login')}?next={reverse('roadmaps:list')}",
            {"username": "maria", "password": PASSWORD},
        )

        self.assertRedirects(response, reverse("roadmaps:list"))

    def test_login_ignores_an_external_next_parameter(self):
        response = self.client.post(
            f"{reverse('accounts:login')}?next=https://evil.example/",
            {"username": "maria", "password": PASSWORD},
        )

        self.assertRedirects(response, reverse("home"))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("accounts:logout"))

        self.assertEqual(response.status_code, 405)
        self.assertTrue(get_user(self.client).is_authenticated)

    def test_logout_ends_the_session(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("accounts:logout"))

        self.assertRedirects(response, reverse("home"))
        self.assertFalse(get_user(self.client).is_authenticated)


class NavigationLinksTests(TestCase):
    def test_visitors_see_login_and_register_links(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, reverse("accounts:login"))
        self.assertContains(response, reverse("accounts:register"))
        self.assertNotContains(response, reverse("accounts:logout"))

    def test_logged_in_users_see_their_name_and_a_logout_button(self):
        user = User.objects.create_user("maria", email="maria@example.com")
        self.client.force_login(user)

        response = self.client.get(reverse("home"))

        self.assertContains(response, "Hi, maria")
        self.assertContains(response, reverse("accounts:logout"))
        self.assertNotContains(response, reverse("accounts:register"))
