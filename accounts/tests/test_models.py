from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import User


class UserModelTests(TestCase):
    def test_project_uses_the_custom_user_model(self):
        self.assertIs(get_user_model(), User)

    def test_email_is_stored_trimmed_and_lowercase(self):
        user = User.objects.create_user(
            "maria", email="  Maria.Ivanova@Example.COM "
        )

        self.assertEqual(user.email, "maria.ivanova@example.com")

    def test_superuser_email_is_lowercased_too(self):
        admin = User.objects.create_superuser(
            "admin", email="Admin@Example.com", password="irrelevant"
        )

        self.assertEqual(admin.email, "admin@example.com")
        self.assertTrue(admin.is_staff and admin.is_superuser)

    def test_database_rejects_a_duplicate_email(self):
        User.objects.create_user("maria", email="maria@example.com")

        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user("other", email="MARIA@example.com")

    def test_validation_reports_a_duplicate_email_ignoring_case(self):
        User.objects.create_user("maria", email="maria@example.com")
        duplicate = User(username="other", email="Maria@Example.com", password="x")

        with self.assertRaises(ValidationError) as context:
            duplicate.full_clean()

        self.assertEqual(
            context.exception.message_dict["email"],
            ["An account with this email address already exists."],
        )

    def test_email_is_required(self):
        user = User(username="maria", email="", password="x")

        with self.assertRaises(ValidationError) as context:
            user.full_clean()

        self.assertIn("email", context.exception.message_dict)
