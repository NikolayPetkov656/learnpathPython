from django.core import mail
from django.test import TestCase

from accounts.models import User
from config import celery_app
from steps.models import Step

from .models import Roadmap
from .tasks import send_weekly_digest


def add_steps(roadmap, done, total):
    for position in range(1, total + 1):
        Step.objects.create(
            roadmap=roadmap,
            title=f"Step {position}",
            description="Something to learn here.",
            position=position,
            is_completed=position <= done,
        )


class WeeklyDigestTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.open_roadmap = Roadmap.objects.create(
            title="Django Basics", description="Learn the fundamentals."
        )
        add_steps(cls.open_roadmap, done=1, total=3)
        cls.finished_roadmap = Roadmap.objects.create(
            title="Git Basics", description="Learn version control."
        )
        add_steps(cls.finished_roadmap, done=2, total=2)
        cls.empty_roadmap = Roadmap.objects.create(
            title="Empty Path", description="No steps added yet."
        )

        cls.maria = User.objects.create_user("maria", "maria@example.com")
        cls.ivan = User.objects.create_user("ivan", "ivan@example.com")
        cls.finished_fan = User.objects.create_user("fan", "fan@example.com")
        cls.empty_fan = User.objects.create_user("empty", "empty@example.com")
        cls.lurker = User.objects.create_user("lurker", "lurker@example.com")
        cls.inactive = User.objects.create_user(
            "gone", "gone@example.com", is_active=False
        )

        cls.open_roadmap.followers.add(cls.maria, cls.ivan, cls.inactive)
        cls.finished_roadmap.followers.add(cls.finished_fan, cls.maria)
        cls.empty_roadmap.followers.add(cls.empty_fan)

    def test_only_active_followers_of_unfinished_roadmaps_get_a_digest(self):
        sent = send_weekly_digest()

        self.assertEqual(sent, 2)
        self.assertEqual(
            sorted(message.to[0] for message in mail.outbox),
            ["ivan@example.com", "maria@example.com"],
        )

    def test_digest_lists_only_unfinished_roadmaps_with_correct_counts(self):
        send_weekly_digest()

        body = next(
            message.body
            for message in mail.outbox
            if message.to == ["maria@example.com"]
        )

        self.assertIn("Hi maria,", body)
        self.assertIn("- Django Basics: 1 of 3 done", body)
        self.assertNotIn("Git Basics", body)

    def test_nothing_is_sent_when_every_followed_roadmap_is_finished(self):
        Step.objects.filter(roadmap=self.open_roadmap).update(
            is_completed=True
        )

        self.assertEqual(send_weekly_digest(), 0)
        self.assertEqual(len(mail.outbox), 0)


class BeatScheduleTests(TestCase):
    def test_schedule_points_to_a_registered_task(self):
        schedule = celery_app.conf.beat_schedule

        self.assertIn("weekly-digest", schedule)
        self.assertIn(schedule["weekly-digest"]["task"], celery_app.tasks)
