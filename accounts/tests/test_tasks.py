from unittest.mock import patch

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from kombu.exceptions import OperationalError

from accounts.models import User
from accounts.tasks import send_welcome_email
from config import celery_app

PASSWORD = "Str0ng-Test-Passw0rd"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class WelcomeEmailTests(TestCase):
    def setUp(self):
        original = celery_app.conf.task_always_eager
        celery_app.conf.task_always_eager = True
        self.addCleanup(
            setattr, celery_app.conf, "task_always_eager", original
        )

    def register(self):
        return self.client.post(
            reverse("accounts:register"),
            {
                "username": "maria",
                "email": "Maria@Example.com",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )

    def test_registering_sends_one_welcome_email_to_the_new_user(self):
        response = self.register()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)

        message = mail.outbox[0]

        self.assertEqual(message.subject, "Welcome to LearnPath")
        self.assertEqual(message.to, ["maria@example.com"])
        self.assertIn("Hi maria,", message.body)

    def test_registration_still_works_when_the_queue_is_down(self):
        with patch.object(
            send_welcome_email, "delay", side_effect=OperationalError
        ):
            with self.assertLogs("accounts.views", level="ERROR"):
                response = self.register()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username="maria").exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_failed_registration_sends_no_email(self):
        response = self.client.post(
            reverse("accounts:register"), {"username": "maria"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_task_does_nothing_for_a_user_that_no_longer_exists(self):
        self.assertEqual(send_welcome_email(999999), 0)
        self.assertEqual(len(mail.outbox), 0)
