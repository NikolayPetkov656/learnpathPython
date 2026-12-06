from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import User


class UserModelTests(TestCase):
    def test_email_is_stored_trimmed_and_lowercase(self):
        user = User.objects.create_user(
            "maria", email="  Maria.Ivanova@Example.COM "
        )

        self.assertEqual(user.email, "maria.ivanova@example.com")

    def test_validation_reports_a_duplicate_email_ignoring_case(self):
        User.objects.create_user("maria", email="maria@example.com")
        duplicate = User(username="other", email="Maria@Example.com", password="x")

        with self.assertRaises(ValidationError) as context:
            duplicate.full_clean()

        self.assertEqual(
            context.exception.message_dict["email"],
            ["An account with this email address already exists."],
        )
