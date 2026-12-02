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

    def test_secret_key_is_read_from_the_environment(self):
        loaded = load_settings(SECRET_KEY="private-value")

        self.assertEqual(loaded["SECRET_KEY"], "private-value")


class EnvironmentSettingsTests(SimpleTestCase):
    def test_debug_is_off_unless_explicitly_enabled(self):
        self.assertFalse(load_settings(SECRET_KEY="x")["DEBUG"])
        self.assertFalse(load_settings(SECRET_KEY="x", DEBUG="no")["DEBUG"])
        self.assertTrue(load_settings(SECRET_KEY="x", DEBUG="True")["DEBUG"])

    def test_allowed_hosts_default_to_the_local_machine(self):
        loaded = load_settings(SECRET_KEY="x")

        self.assertEqual(loaded["ALLOWED_HOSTS"], ["127.0.0.1", "localhost"])

    def test_comma_separated_lists_are_split_and_trimmed(self):
        loaded = load_settings(
            SECRET_KEY="x",
            ALLOWED_HOSTS="example.com, www.example.com ,",
            CSRF_TRUSTED_ORIGINS="https://example.com",
        )

        self.assertEqual(
            loaded["ALLOWED_HOSTS"], ["example.com", "www.example.com"]
        )
        self.assertEqual(
            loaded["CSRF_TRUSTED_ORIGINS"], ["https://example.com"]
        )

    def test_empty_trusted_origins_give_an_empty_list(self):
        loaded = load_settings(SECRET_KEY="x", CSRF_TRUSTED_ORIGINS="")

        self.assertEqual(loaded["CSRF_TRUSTED_ORIGINS"], [])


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

    def test_sqlite_is_used_when_db_name_is_empty(self):
        loaded = load_settings(SECRET_KEY="x", DB_NAME="")

        self.assertEqual(
            loaded["DATABASES"]["default"]["ENGINE"],
            "django.db.backends.sqlite3",
        )
