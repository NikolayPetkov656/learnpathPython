from django.test import TestCase
from django.urls import reverse

from .models import Roadmap


class RoadmapSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.django = Roadmap.objects.create(
            title="Django Basics",
            description="Learn models, views and templates.",
            difficulty=Roadmap.Difficulty.BEGINNER,
        )
        cls.docker = Roadmap.objects.create(
            title="Docker Deep Dive",
            description="Containers for Django deployments.",
            difficulty=Roadmap.Difficulty.ADVANCED,
        )
        cls.sql = Roadmap.objects.create(
            title="SQL Joins",
            description="Practice relational queries every day.",
            difficulty=Roadmap.Difficulty.INTERMEDIATE,
        )
        cls.url = reverse("roadmaps:list")

    def listed(self, **params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return response, list(response.context["roadmaps"])

    def test_search_matches_title_and_description_ignoring_case_and_spaces(self):
        _, found = self.listed(q="  DJANGO  ")

        self.assertEqual(found, [self.django, self.docker])

    def test_difficulty_filter_keeps_only_that_level(self):
        _, found = self.listed(difficulty="intermediate")

        self.assertEqual(found, [self.sql])

    def test_invalid_difficulty_shows_error_and_lists_everything(self):
        response, found = self.listed(difficulty="expert", q="sql")

        self.assertEqual(len(found), 3)
        self.assertIn("difficulty", response.context["form"].errors)
        self.assertContains(response, "Select a valid choice")
