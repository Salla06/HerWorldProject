"""Quiz rules and the "My path" activity list (project lead's spec, 19 Dec 2026; built 20 Dec 2026)."""
from django.core.management import call_command
from django.test import TestCase
from django.utils import translation

from accounts.models import User

from .models import Activity, Attempt


class QuizRulesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.quiz = Activity.objects.get(slug="civic-basics-quiz")
        cls.questions = list(cls.quiz.questions.prefetch_related("choices"))
        cls.member = User.objects.create_user(
            email="ani@example.com", password="apricot-river-7", display_name="Ani", goals="citizenship",
            application_status=User.Application.ACCEPTED)

    def setUp(self):
        # Pages are checked in English; the default language (Armenian) would also prefix URLs.
        translation.activate("en")
        self.addCleanup(translation.deactivate)
        self.url = self.quiz.get_absolute_url()

    def right(self, n):
        return self.questions[n - 1].choices.get(is_correct=True)

    def wrong(self, n):
        return self.questions[n - 1].choices.filter(is_correct=False).first()

    def test_seeded_quiz_has_the_leads_content(self):
        self.assertEqual(len(self.questions), 3)
        for q in self.questions:
            self.assertEqual(q.choices.count(), 3)
            self.assertEqual(q.choices.filter(is_correct=True).count(), 1)
            self.assertTrue(q.explanation)
        self.assertTrue(self.quiz.source_url.startswith("https://"))

    def test_intro_shows_notice_and_source(self):
        r = self.client.get(self.url)
        self.assertContains(r, "Start quiz")
        self.assertContains(r, self.quiz.notice)
        self.assertContains(r, 'rel="noopener noreferrer"')

    def test_page_does_not_reveal_the_answer_before_checking(self):
        r = self.client.get(self.url + "?q=1&restart=1")
        self.assertContains(r, 'type="radio"', count=3)
        self.assertContains(r, "Check answer")
        self.assertNotContains(r, "correct")  # no class or attribute marks the right choice
        self.assertNotContains(r, self.questions[0].explanation)

    def test_no_choice_asks_for_one(self):
        self.client.get(self.url + "?q=1&restart=1")
        r = self.client.post(self.url + "?q=1", {})
        self.assertContains(r, "Choose an answer first.")
        self.assertContains(r, 'role="alert"')

    def test_wrong_answer_keeps_the_question_open_with_explanation(self):
        self.client.get(self.url + "?q=1&restart=1")
        r = self.client.post(self.url + "?q=1", {"choice": self.wrong(1).id})
        self.assertContains(r, "Try another answer.")
        self.assertContains(r, self.questions[0].explanation)
        self.assertContains(r, "Check answer")
        self.assertNotContains(r, "Next question")
        # Cannot jump to question 2 through the address bar.
        r = self.client.get(self.url + "?q=2")
        self.assertRedirects(r, self.url + "?q=1", fetch_redirect_response=False)
        r = self.client.get(self.url + "?done=1")
        self.assertRedirects(r, self.url + "?q=1", fetch_redirect_response=False)

    def test_right_answer_opens_the_next_question(self):
        self.client.get(self.url + "?q=1&restart=1")
        r = self.client.post(self.url + "?q=1", {"choice": self.right(1).id})
        self.assertContains(r, "feedback good")
        self.assertContains(r, self.questions[0].explanation)
        self.assertContains(r, "Next question")
        self.assertNotContains(r, "Check answer")
        self.assertEqual(self.client.get(self.url + "?q=2").status_code, 200)

    def test_choice_from_another_question_is_refused(self):
        self.client.get(self.url + "?q=1&restart=1")
        r = self.client.post(self.url + "?q=1", {"choice": self.right(2).id})
        self.assertContains(r, "Choose an answer first.")

    def finish(self):
        self.client.get(self.url + "?q=1&restart=1")
        for n in range(1, 4):
            self.client.post(f"{self.url}?q={n}", {"choice": self.right(n).id})
        return self.client.get(self.url + "?done=1")

    def test_participant_result_is_saved_and_shown_on_my_path(self):
        self.client.force_login(self.member)
        r = self.client.get(self.url + "?q=1&restart=1")
        self.assertNotContains(r, "Practice mode.")
        path = self.client.get("/en/my-path/")
        rows = {row["activity"].slug: row["state"] for row in path.context["programme"]}
        self.assertEqual(rows["civic-basics-quiz"], "active")
        self.assertContains(path, "In progress")

        r = self.finish()
        self.assertContains(r, "Your result is saved.")
        attempt = Attempt.objects.get(user=self.member, activity=self.quiz)
        self.assertEqual((attempt.score, attempt.total), (3, 3))
        self.assertIsNotNone(attempt.completed_at)

        path = self.client.get("/en/my-path/")
        rows = {row["activity"].slug: row["state"] for row in path.context["programme"]}
        self.assertEqual(rows["civic-basics-quiz"], "done")
        self.assertEqual(path.context["programme_done"], 1)
        self.assertContains(path, "Completed activities: 1 of 3")
        self.assertNotEqual(path.context["programme_next"], self.quiz)

    def test_retake_never_erases_credit(self):
        self.client.force_login(self.member)
        self.finish()
        self.client.get(self.url + "?q=1&restart=1")
        self.client.post(self.url + "?q=1", {"choice": self.wrong(1).id})
        attempt = Attempt.objects.get(user=self.member, activity=self.quiz)
        self.assertIsNotNone(attempt.completed_at)
        self.assertEqual(attempt.score, 3)

    def test_pending_applicant_practises_without_saving(self):
        pending = User.objects.create_user(email="new@example.com", password="apricot-river-7",
                                           display_name="New", goals="work")
        self.client.force_login(pending)
        r = self.finish()
        self.assertContains(r, "until the team accepts you into the pilot")
        self.assertFalse(Attempt.objects.filter(user=pending).exists())

    def test_three_activities_count_and_lessons_do_not(self):
        path_slugs = {a.slug for a in Activity.objects.filter(counts_for_certificate=True)}
        self.assertIn("civic-basics-quiz", path_slugs)
        self.assertIn("interview-practice", path_slugs)
        self.assertNotIn("armenia-at-a-glance", path_slugs)
        self.assertNotIn("your-story-with-examples", path_slugs)
