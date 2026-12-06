from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from roadmaps.models import Roadmap

from .models import Review

PASSWORD = "Str0ng-Test-Passw0rd"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class ReviewTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            "maria", "maria@example.com", PASSWORD
        )
        cls.other = User.objects.create_user(
            "ivan", "ivan@example.com", PASSWORD
        )
        cls.roadmap = Roadmap.objects.create(
            title="Django Basics",
            description="Learn the Django fundamentals.",
        )

    def create_review(self, author, rating=4):
        return Review.objects.create(
            roadmap=self.roadmap,
            author=author,
            rating=rating,
            comment="A clear and useful roadmap.",
        )

    def login_redirect(self, url):
        return f"{reverse('accounts:login')}?next={url}"


class ReviewCreateTests(ReviewTestCase):
    def setUp(self):
        self.url = reverse(
            "reviews:create", kwargs={"roadmap_pk": self.roadmap.pk}
        )
        self.data = {"rating": 5, "comment": "Clear and well structured."}

    def test_anonymous_visitor_is_sent_to_login_and_nothing_is_created(self):
        response = self.client.post(self.url, self.data)

        self.assertRedirects(response, self.login_redirect(self.url))
        self.assertFalse(Review.objects.exists())

    def test_second_review_by_the_same_author_is_rejected(self):
        self.create_review(self.author)
        self.client.force_login(self.author)

        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, "You have already reviewed this roadmap."
        )
        self.assertEqual(Review.objects.count(), 1)


class ReviewDeleteTests(ReviewTestCase):
    def setUp(self):
        self.review = self.create_review(self.author)
        self.url = reverse("reviews:delete", args=[self.review.pk])

    def test_another_user_cannot_delete_the_review(self):
        self.client.force_login(self.other)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Review.objects.exists())
