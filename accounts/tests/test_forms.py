from django.test import TestCase

from accounts.forms import LoginForm, RegisterForm
from accounts.models import User

PASSWORD = "Str0ng-Test-Passw0rd"


class RegisterFormTests(TestCase):
    def build_data(self, **overrides):
        data = {
            "username": "maria",
            "email": "Maria@Example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        data.update(overrides)

        return data

    def test_email_that_differs_only_in_case_is_rejected(self):
        User.objects.create_user("existing", email="existing@example.com")

        form = RegisterForm(data=self.build_data(email="EXISTING@example.com"))

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["email"],
            ["An account with this email address already exists."],
        )


class LoginFormTests(TestCase):
    def test_wrong_credentials_show_a_friendly_message(self):
        form = LoginForm(data={"username": "nobody", "password": "wrong"})

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.non_field_errors(),
            ["The username or password you entered is incorrect."],
        )
