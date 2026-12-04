from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from resources.models import Resource
from roadmaps.models import Roadmap
from steps.models import Step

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

    def test_author_and_roadmap_come_from_the_request_not_the_form(self):
        self.client.force_login(self.other)

        response = self.client.post(
            self.url, {**self.data, "author": self.author.pk}, follow=True
        )

        review = Review.objects.get()

        self.assertRedirects(
            response, reverse("roadmaps:detail", args=[self.roadmap.pk])
        )
        self.assertEqual(review.author, self.other)
        self.assertEqual(review.roadmap, self.roadmap)
        self.assertContains(response, "Your review has been added.")

    def test_second_review_by_the_same_author_is_rejected(self):
        self.create_review(self.author)
        self.client.force_login(self.author)

        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, "You have already reviewed this roadmap."
        )
        self.assertEqual(Review.objects.count(), 1)

    def test_invalid_rating_and_short_comment_are_rejected(self):
        self.client.force_login(self.author)

        response = self.client.post(
            self.url, {"rating": 9, "comment": "short"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("rating", response.context["form"].errors)
        self.assertIn("comment", response.context["form"].errors)
        self.assertFalse(Review.objects.exists())


class ReviewDeleteTests(ReviewTestCase):
    def setUp(self):
        self.review = self.create_review(self.author)
        self.url = reverse("reviews:delete", args=[self.review.pk])

    def test_author_can_delete_their_review(self):
        self.client.force_login(self.author)

        response = self.client.post(self.url)

        self.assertRedirects(
            response, reverse("roadmaps:detail", args=[self.roadmap.pk])
        )
        self.assertFalse(Review.objects.exists())

    def test_another_user_cannot_delete_the_review(self):
        self.client.force_login(self.other)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Review.objects.exists())


class RoadmapReviewsDisplayTests(ReviewTestCase):
    def test_detail_page_lists_reviews_and_the_average_rating(self):
        self.create_review(self.author, rating=5)
        self.create_review(self.other, rating=4)

        response = self.client.get(
            reverse("roadmaps:detail", args=[self.roadmap.pk])
        )

        self.assertContains(response, "4.5 / 5")
        self.assertContains(response, "maria")
        self.assertContains(response, "ivan")


class WriteViewsRequireLoginTests(ReviewTestCase):
    def test_anonymous_visitors_are_sent_to_login_on_every_write_view(self):
        self.roadmap.owner = self.author
        self.roadmap.save()
        step = Step.objects.create(
            roadmap=self.roadmap,
            title="Learn views",
            description="Read about class-based views.",
        )
        resource = Resource.objects.create(
            title="Django docs",
            url="https://docs.djangoproject.com/",
            owner=self.author,
        )
        urls = [
            reverse("roadmaps:create"),
            reverse("roadmaps:edit", args=[self.roadmap.pk]),
            reverse("roadmaps:delete", args=[self.roadmap.pk]),
            reverse("steps:create"),
            reverse("steps:edit", args=[step.pk]),
            reverse("steps:delete", args=[step.pk]),
            reverse("resources:create"),
            reverse("resources:edit", args=[resource.pk]),
            reverse("resources:delete", args=[resource.pk]),
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertRedirects(response, self.login_redirect(url))

        self.client.force_login(self.author)

        for url in urls:
            with self.subTest(url=url, logged_in=True):
                self.assertEqual(self.client.get(url).status_code, 200)
