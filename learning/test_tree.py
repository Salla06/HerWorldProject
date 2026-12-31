"""The learner's Home as a tree (owner's approval of the direction, 30 Dec 2026)."""
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from surveys.registration import registration_survey
from surveys.testing import complete_registration

from .models import Activity, Track
from .progress import certificate_activities, record_completion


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


class FlowerPagesTests(TestCase):
    """Living tree, step 4: quiz result, certificate page, account and questionnaire."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.user = User.objects.create_user(
            email="ani@example.org", password="apricot-river-7", display_name="Ani", goals="work",
            email_verified_at=timezone.now(), application_status=User.Application.ACCEPTED)

    def setUp(self):
        self.client.force_login(self.user)

    def test_quiz_result_has_a_dark_petal_for_each_first_try(self):
        complete_registration(self.user)
        quiz = Activity.objects.get(slug="civic-basics-quiz")
        url = quiz.get_absolute_url()
        self.client.get(f"{url}?q=1&restart=1")
        questions = list(quiz.questions.prefetch_related("choices"))
        for n, question in enumerate(questions, 1):
            right = next(c for c in question.choices.all() if c.is_correct)
            if n == 1:  # one wrong try on the first question
                wrong = next(c for c in question.choices.all() if not c.is_correct)
                r = self.client.post(f"{url}?q={n}", {"choice": wrong.pk})
                self.assertFalse(any(p["open"] for p in r.context["flower"]))  # nothing moves on a wrong answer
                self.assertNotContains(r, "new-petal")
            r = self.client.post(f"{url}?q={n}", {"choice": right.pk})
            self.assertEqual([p["open"] for p in r.context["flower"]], [i <= n for i in range(1, len(questions) + 1)])
            self.assertEqual(r.context["flower"][0]["right"], False)
            self.assertContains(r, "new-petal", count=1)
            self.assertNotContains(self.client.get(f"{url}?q={n}"), "new-petal")  # it opens once
        r = self.client.get(f"{url}?done=1")
        self.assertEqual([p["right"] for p in r.context["petals"]], [True] * (len(questions) - 1) + [False])
        self.assertContains(r, "See your flowers")  # the result was saved

    def test_branch_above_a_lesson_has_a_step_for_each_activity(self):
        complete_registration(self.user)
        activity = Activity.objects.get(slug="civic-basics-quiz")
        first = activity.track.published_activities().first()
        record_completion(self.user, first)
        nodes = self.client.get(activity.get_absolute_url()).context["twig"]["nodes"]
        self.assertEqual(len(nodes), activity.track.published_activities().count())
        self.assertEqual([(n["done"], n["current"]) for n in nodes[:2]], [(True, False), (False, True)])

    def test_certificate_page_shows_each_activity_then_petals_once(self):
        complete_registration(self.user)
        page = "/en/certificate/"
        activities = list(certificate_activities())
        r = self.client.get(page)
        for activity in activities:
            self.assertContains(r, activity.title)
        self.assertNotContains(r, "branch.svg")  # the branch comes with the certificate
        for activity in activities:
            record_completion(self.user, activity, 3, 3)
        r = self.client.post(page, {"name": "Ani Example"}, follow=True)
        self.assertContains(r, "branch.svg")
        self.assertContains(r, "data-shed")
        self.assertNotContains(self.client.get(page), "data-shed")

    def test_account_opens_with_her_flowers_and_does_not_jump_to_the_password(self):
        complete_registration(self.user)
        record_completion(self.user, Activity.objects.get(slug="rights-quiz"), 5, 6)
        r = self.client.get("/en/account/")
        self.assertContains(r, "Your pressed flowers")
        self.assertNotContains(r, "autofocus")

    def test_account_without_a_finished_quiz_has_no_empty_flower_box(self):
        complete_registration(self.user)
        self.assertNotContains(self.client.get("/en/account/"), "Your pressed flowers")

    def test_questionnaire_draws_five_answers_and_keeps_their_numbers(self):
        survey = registration_survey()
        r = self.client.get(f"/en{survey.get_absolute_url()[3:]}")
        scales = survey.questions.filter(kind="scale")
        self.assertContains(r, 'class="field scale"', count=scales.count())
        for number in "12345":
            self.assertContains(r, f"<span>{number}</span>", count=scales.count())
        self.assertNotContains(r, "<canvas")  # nothing falls while she reads
