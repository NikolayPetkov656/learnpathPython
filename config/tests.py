import os
import runpy
from pathlib import Path
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

SETTINGS_PATH = Path(__file__).resolve().parent / "settings.py"


def load_settings(**environment):
    with mock.patch.dict(os.environ, environment, clear=True):
        with mock.patch("dotenv.load_dotenv"):
            return runpy.run_path(str(SETTINGS_PATH))


class SecretKeyTests(SimpleTestCase):
    def test_missing_secret_key_stops_the_project_with_a_clear_message(self):
        with self.assertRaisesMessage(ImproperlyConfigured, ".env.example"):
            load_settings()


class EnvironmentSettingsTests(SimpleTestCase):
    def test_debug_is_off_unless_explicitly_enabled(self):
        self.assertFalse(load_settings(SECRET_KEY="x")["DEBUG"])
        self.assertFalse(load_settings(SECRET_KEY="x", DEBUG="no")["DEBUG"])
        self.assertTrue(load_settings(SECRET_KEY="x", DEBUG="True")["DEBUG"])


class DatabaseSettingsTests(SimpleTestCase):
    def test_postgresql_is_used_when_db_name_is_set(self):
        loaded = load_settings(
            SECRET_KEY="x",
            DB_NAME="learnpath",
            DB_USER="learner",
            DB_PASSWORD="secret",
            DB_HOST="db.local",
            DB_PORT="5433",
        )

        self.assertEqual(
            loaded["DATABASES"]["default"],
            {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": "learnpath",
                "USER": "learner",
                "PASSWORD": "secret",
                "HOST": "db.local",
                "PORT": "5433",
            },
        )


class HttpsSettingsTests(SimpleTestCase):
    def test_https_flag_turns_on_secure_cookies_redirect_and_hsts(self):
        loaded = load_settings(SECRET_KEY="x", HTTPS_ENABLED="True")

        self.assertTrue(loaded["SECURE_SSL_REDIRECT"])
        self.assertTrue(loaded["SESSION_COOKIE_SECURE"])
        self.assertTrue(loaded["CSRF_COOKIE_SECURE"])
        self.assertGreater(loaded["SECURE_HSTS_SECONDS"], 0)
        self.assertEqual(
            loaded["SECURE_PROXY_SSL_HEADER"],
            ("HTTP_X_FORWARDED_PROTO", "https"),
        )
