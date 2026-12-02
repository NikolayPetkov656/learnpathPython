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

    def test_valid_data_is_accepted(self):
        form = RegisterForm(data=self.build_data())

        self.assertTrue(form.is_valid(), form.errors)

    def test_email_that_differs_only_in_case_is_rejected(self):
        User.objects.create_user("existing", email="existing@example.com")

        form = RegisterForm(data=self.build_data(email="EXISTING@example.com"))

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["email"],
            ["An account with this email address already exists."],
        )

    def test_mismatched_passwords_show_a_friendly_message(self):
        form = RegisterForm(data=self.build_data(password2="different"))

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["password2"],
            ["The two passwords do not match."],
        )

    def test_required_fields_have_custom_messages(self):
        form = RegisterForm(data={})

        self.assertEqual(form.errors["username"], ["Please choose a username."])
        self.assertEqual(
            form.errors["email"], ["Please enter your email address."]
        )

    def test_fields_have_labels_and_placeholders(self):
        form = RegisterForm()

        self.assertEqual(form.fields["email"].label, "Email address")
        self.assertEqual(
            form.fields["email"].widget.attrs["placeholder"],
            "name@example.com",
        )
        self.assertIn("form-control", form.fields["username"].widget.attrs["class"])


class LoginFormTests(TestCase):
    def test_wrong_credentials_show_a_friendly_message(self):
        form = LoginForm(data={"username": "nobody", "password": "wrong"})

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.non_field_errors(),
            ["The username or password you entered is incorrect."],
        )
