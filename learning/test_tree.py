"""The learner's Home as a tree (owner's approval of the direction, 30 Dec 2026)."""
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from surveys.testing import complete_registration

from .models import Activity, Track
from .progress import record_completion


class TreeTests(TestCase):
    HOME = "/en/my-path/"

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.user = complete_registration(User.objects.create_user(
            email="ani@example.org", password="apricot-river-7", display_name="Ani", goals="work",
            email_verified_at=timezone.now(), application_status=User.Application.ACCEPTED))
        cls.final = Track.objects.get(slug="academy-final")

    def setUp(self):
        self.client.force_login(self.user)

    def rows(self):
        self.page = self.client.get(self.HOME)
        return {row["track"].slug: row for p in self.page.context["pathways"] for row in p["tracks"]}

    def test_every_topic_is_on_the_page_with_a_link_that_works_without_javascript(self):
        rows = self.rows()
        self.assertEqual(len(rows), Track.objects.filter(is_published=True).count())
        for row in rows.values():
            self.assertContains(self.page, f'href="{row["track"].get_absolute_url()}"')
            self.assertIsNotNone(row["place"], row["track"])

    def test_buds_open_as_she_finishes_activities(self):
        def opened(row):
            return sum(f["symbol"] == "flower" for f in row["blossom"])
        lesson, quiz = Track.objects.get(slug="digital-confidence").activities.all()
        row = self.rows()["digital-confidence"]
        self.assertEqual((row["state"], opened(row)), ("ready", 0))
        record_completion(self.user, lesson)
        row = self.rows()["digital-confidence"]
        self.assertEqual((row["state"], row["change"]), ("started", "grew"))
        self.assertTrue(0 < opened(row) < len(row["blossom"]))
        record_completion(self.user, quiz, 1, 3)
        row = self.rows()["digital-confidence"]
        self.assertEqual((row["state"], opened(row)), ("done", len(row["blossom"])))
        self.assertEqual(self.rows()["digital-confidence"]["change"], "")  # played once

    def test_an_opened_topic_is_announced_once(self):
        self.assertEqual(self.rows()["academy-final"]["state"], "locked")
        self.assertContains(self.page, "Go to the quiz")
        self.assertNotContains(self.page, "A new topic is open for you:")
        record_completion(self.user, self.final.required_quiz, 4, 4, finished_run=True)
        self.assertEqual(self.rows()["academy-final"]["change"], "opened")
        self.assertContains(self.page, "A new topic is open for you:")
        self.assertEqual(self.page.context["picked"]["track"], self.final)
        self.rows()
        self.assertNotContains(self.page, "A new topic is open for you:")

    def test_first_visit_plays_nothing(self):
        record_completion(self.user, self.final.required_quiz, 4, 4)
        self.assertFalse([slug for slug, row in self.rows().items() if row["change"]])

    def test_a_topic_the_drawing_has_no_place_for_is_still_shown(self):
        for category in ("digital", "entrepreneurship"):
            Track.objects.create(title_en=f"Extra {category}", slug=f"extra-{category}", category=category, order=99,
                                 level=self.final.required_quiz.track.level)
        rows = self.rows()
        for slug in ("extra-digital", "extra-entrepreneurship"):
            self.assertIsNone(rows[slug]["place"])
            self.assertContains(self.page, f"/en/learn/{slug}/")

    def test_a_finished_quiz_leaves_a_flower_with_a_petal_per_question(self):
        self.assertNotContains(self.client.get(self.HOME), "Your pressed flowers")
        record_completion(self.user, Activity.objects.get(slug="rights-quiz"), 5, 6)
        flower, = self.client.get(self.HOME).context["quiz_flowers"]
        self.assertEqual([p["right"] for p in flower["petals"]], [True] * 5 + [False])
