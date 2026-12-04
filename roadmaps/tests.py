from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User

from .forms import RoadmapForm
from .models import Roadmap

PASSWORD = "Str0ng-Test-Passw0rd"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class FollowRoadmapTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "maria", "maria@example.com", PASSWORD
        )
        cls.roadmap = Roadmap.objects.create(
            title="Django Basics",
            description="Learn the Django fundamentals.",
        )
        cls.url = reverse("roadmaps:follow", args=[cls.roadmap.pk])
        cls.detail_url = reverse("roadmaps:detail", args=[cls.roadmap.pk])

    def test_anonymous_visitor_is_sent_to_login_and_nobody_follows(self):
        response = self.client.post(self.url)

        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={self.url}"
        )
        self.assertFalse(self.roadmap.followers.exists())

    def test_posting_follows_and_posting_again_unfollows(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, follow=True)

        self.assertRedirects(response, self.detail_url)
        self.assertContains(response, "You are now following Django Basics.")
        self.assertIn(self.user, self.roadmap.followers.all())

        response = self.client.post(self.url, follow=True)

        self.assertContains(response, "You stopped following Django Basics.")
        self.assertFalse(self.roadmap.followers.exists())

    def test_follow_url_does_not_accept_get_requests(self):
        self.client.force_login(self.user)

        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_detail_page_shows_follower_count_and_button_state(self):
        response = self.client.get(self.detail_url)

        self.assertContains(response, "0 followers")
        self.assertContains(response, "Log in to follow")

        self.roadmap.followers.add(self.user)
        self.client.force_login(self.user)

        response = self.client.get(self.detail_url)

        self.assertContains(response, "1 follower")
        self.assertNotContains(response, "1 followers")
        self.assertContains(response, "Unfollow")

    def test_profile_page_lists_followed_roadmaps(self):
        profile_url = reverse(
            "accounts:profile-detail", args=[self.user.username]
        )

        self.assertContains(
            self.client.get(profile_url), "is not following any roadmaps yet"
        )

        self.roadmap.followers.add(self.user)

        self.assertContains(self.client.get(profile_url), "Django Basics")


class RoadmapFormTests(TestCase):
    def test_title_extra_whitespace_is_collapsed(self):
        form = RoadmapForm(
            data={
                "title": "  Django    Basics  ",
                "description": "Learn the Django fundamentals.",
                "difficulty": Roadmap.Difficulty.BEGINNER,
            }
        )

        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["title"], "Django Basics")


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class RoadmapOwnershipTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            "maria", "maria@example.com", PASSWORD
        )
        cls.stranger = User.objects.create_user(
            "ivan", "ivan@example.com", PASSWORD
        )
        cls.roadmap = Roadmap.objects.create(
            title="Django Basics",
            description="Learn the Django fundamentals.",
            owner=cls.owner,
        )
        cls.edit_url = reverse("roadmaps:edit", args=[cls.roadmap.pk])
        cls.delete_url = reverse("roadmaps:delete", args=[cls.roadmap.pk])
        cls.detail_url = reverse("roadmaps:detail", args=[cls.roadmap.pk])
        cls.data = {
            "title": "Changed title",
            "description": "A completely new description.",
            "difficulty": Roadmap.Difficulty.ADVANCED,
        }

    def test_creating_a_roadmap_makes_the_user_its_owner(self):
        self.client.force_login(self.owner)

        self.client.post(
            reverse("roadmaps:create"),
            {**self.data, "owner": self.stranger.pk},
        )

        self.assertEqual(
            Roadmap.objects.get(title="Changed title").owner, self.owner
        )

    def test_a_stranger_cannot_edit_or_delete_the_roadmap(self):
        self.client.force_login(self.stranger)

        self.assertEqual(self.client.get(self.edit_url).status_code, 403)
        self.assertEqual(
            self.client.post(self.edit_url, self.data).status_code, 403
        )
        self.assertEqual(self.client.post(self.delete_url).status_code, 403)

        self.roadmap.refresh_from_db()
        self.assertEqual(self.roadmap.title, "Django Basics")

    def test_the_owner_can_edit_and_delete_the_roadmap(self):
        self.client.force_login(self.owner)

        response = self.client.post(self.edit_url, self.data)

        self.assertRedirects(response, self.detail_url)
        self.roadmap.refresh_from_db()
        self.assertEqual(self.roadmap.title, "Changed title")

        response = self.client.post(self.delete_url)

        self.assertRedirects(response, reverse("roadmaps:list"))
        self.assertFalse(Roadmap.objects.exists())

    def test_manage_buttons_are_hidden_from_strangers(self):
        self.client.force_login(self.stranger)

        response = self.client.get(self.detail_url)

        self.assertNotContains(response, self.edit_url)
        self.assertNotContains(response, self.delete_url)

        self.client.force_login(self.owner)

        response = self.client.get(self.detail_url)

        self.assertContains(response, self.edit_url)
        self.assertContains(response, self.delete_url)

    def test_a_roadmap_without_an_owner_is_closed_to_regular_users(self):
        orphan = Roadmap.objects.create(
            title="Legacy roadmap",
            description="Created before ownership existed.",
        )
        self.client.force_login(self.stranger)

        response = self.client.get(reverse("roadmaps:edit", args=[orphan.pk]))

        self.assertEqual(response.status_code, 403)

    def test_a_model_permission_allows_changing_but_not_deleting(self):
        self.stranger.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="roadmaps", codename="change_roadmap"
            )
        )
        self.client.force_login(self.stranger)

        self.assertEqual(self.client.get(self.edit_url).status_code, 200)
        self.assertEqual(self.client.post(self.delete_url).status_code, 403)
        self.assertTrue(Roadmap.objects.filter(pk=self.roadmap.pk).exists())
