"""Levels, required quizzes and attempts (owner's brief, 30 Dec 2026)."""
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import timezone, translation

from accounts.models import User
from surveys.testing import complete_registration

from .access import JOIN, QUIZ, lock_for
from .models import Activity, Attempt, Choice, Level, MinecraftSession, Question, Track
from .progress import learning_summary, record_completion


class UnlockingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.advanced = Level.objects.get(code="advanced")
        cls.easy_topic = Track.objects.get(slug="job-interview")
        # A 10-question quiz of the advanced level opens the advanced topic: 9 right on the first try.
        cls.quiz = Activity.objects.create(track=cls.easy_topic, kind="quiz", title_en="Harder quiz", order=9,
                                           slug="harder-quiz", level=cls.advanced, counts_for_certificate=False)
        for i in range(10):
            q = Question.objects.create(activity=cls.quiz, order=i, prompt_en=f"Question {i}")
            Choice.objects.create(question=q, order=1, text_en="wrong", is_correct=False)
            Choice.objects.create(question=q, order=2, text_en="right", is_correct=True)
        cls.topic = Track.objects.create(title_en="Advanced interviews", slug="advanced-interviews", category="economic",
                                         level=cls.advanced, required_quiz=cls.quiz, order=9,
                                         required_for_certificate=False)
        cls.lesson = Activity.objects.create(track=cls.topic, kind="lesson", title_en="Salary talks",
                                             slug="salary-talks", body_en="SECRET BODY")
        cls.inner_quiz = Activity.objects.create(track=cls.topic, kind="quiz", title_en="Salary quiz", slug="salary-quiz")
        q = Question.objects.create(activity=cls.inner_quiz, prompt_en="Inner question")
        cls.inner_choice = Choice.objects.create(question=q, text_en="right", is_correct=True)
        cls.scenes = Activity.objects.create(track=cls.topic, kind="scenario", title_en="Salary scene", slug="salary-scene")
        Question.objects.create(activity=cls.scenes, prompt_en="SECRET SCENE")
        cls.minecraft = Activity.objects.create(track=cls.topic, kind="minecraft", title_en="MC", slug="advanced-mc")
        cls.session = MinecraftSession.objects.create(activity=cls.minecraft, place="Online",
                                                      starts_at=timezone.now() + timedelta(days=2))

        def learner(email, **extra):
            return complete_registration(User.objects.create_user(
                email=email, password="apricot-river-7", display_name="Ani", goals="work", **extra))
        cls.member = learner("ani@example.org", application_status=User.Application.ACCEPTED)
        cls.pending = learner("p@example.org")
        cls.staff = User.objects.create_user(email="t@example.org", password="x-pass-1234", display_name="T",
                                             role=User.Role.FACILITATOR, is_staff=True)

    def setUp(self):
        translation.activate("en")
        self.addCleanup(translation.deactivate)

    def run_quiz(self, right):
        """Take the harder quiz with `right` answers found on the first try."""
        url = self.quiz.get_absolute_url()
        self.client.get(url + "?q=1&restart=1")
        for n, q in enumerate(self.quiz.questions.all(), 1):
            if n > right:
                self.client.post(f"{url}?q={n}", {"choice": q.choices.get(is_correct=False).pk})
            self.client.post(f"{url}?q={n}", {"choice": q.choices.get(is_correct=True).pk})
        return self.client.get(url + "?done=1")

    def assertClosed(self):
        """No address or form of the topic shows or saves anything."""
        topic = self.topic.get_absolute_url()
        for a in (self.lesson, self.inner_quiz, self.scenes, self.minecraft):
            for query in ("", "?q=1&restart=1", "?s=1&restart=1", "?done=1"):
                self.assertRedirects(self.client.get(a.get_absolute_url() + query), topic)
        self.client.post(self.inner_quiz.get_absolute_url() + "?q=1", {"choice": self.inner_choice.pk})
        self.client.post(f"/en/activity/{self.lesson.slug}/done/")
        self.client.post(f"/en/minecraft-session/{self.session.pk}/register/")
        self.assertFalse(Attempt.objects.filter(activity__track=self.topic).exists())
        self.assertEqual(self.session.registered.count(), 0)
        page = self.client.get(topic)
        self.assertContains(page, "This topic is locked for now.")
        self.assertNotContains(page, "Salary talks")

    def test_visitor_opens_introductory_topics_only(self):
        self.assertEqual(lock_for(self.client.get("/en/").wsgi_request.user, self.topic), JOIN)
        self.assertClosed()
        self.assertContains(self.client.get(self.topic.get_absolute_url()), "/en/join/?next=")
        self.assertContains(self.client.get("/en/learn/"), "Locked")
        self.assertEqual(self.client.get("/en/activity/your-story-with-examples/").status_code, 200)

    def test_visitor_is_stopped_by_the_level_even_without_a_required_quiz(self):
        Track.objects.filter(pk=self.topic.pk).update(required_quiz=None)
        self.assertRedirects(self.client.get(self.lesson.get_absolute_url()), self.topic.get_absolute_url())
        self.client.force_login(self.member)
        self.assertContains(self.client.get(self.lesson.get_absolute_url()), "SECRET BODY")

    def test_eight_of_ten_keeps_it_locked_and_a_retake_with_nine_opens_it(self):
        self.client.force_login(self.member)
        self.assertClosed()
        r = self.run_quiz(right=8)
        self.assertContains(r, "Right on the first try: 8 of 10.")
        self.assertContains(r, "get at least 90% right on the first try")
        self.assertContains(r, "Retake quiz")
        self.assertClosed()
        r = self.run_quiz(right=9)
        self.assertContains(r, "A new topic is open for you:")
        self.assertContains(self.client.get(self.lesson.get_absolute_url()), "SECRET BODY")
        attempt = Attempt.objects.get(user=self.member, activity=self.quiz)
        self.assertEqual((attempt.score, attempt.total, attempt.tries), (9, 10, 2))
        self.assertContains(self.client.get(self.easy_topic.get_absolute_url()), "Best result: 9 of 10")

    def test_a_worse_retake_or_a_stricter_pass_mark_never_locks_again(self):
        self.client.force_login(self.member)
        self.run_quiz(right=9)
        self.run_quiz(right=0)
        self.assertEqual(Attempt.objects.get(user=self.member, activity=self.quiz).score, 9)
        Level.objects.filter(pk=self.advanced.pk).update(pass_percent=100)
        self.assertIsNone(lock_for(self.member, self.topic))

    def test_pass_mark_is_set_in_the_admin(self):
        self.client.force_login(self.member)
        self.run_quiz(right=8)
        Level.objects.filter(pk=self.advanced.pk).update(pass_percent=80)
        self.assertIsNone(lock_for(self.member, self.topic))

    def test_reloading_the_last_screen_counts_one_attempt(self):
        self.client.force_login(self.member)
        self.run_quiz(right=10)
        for _ in range(3):
            self.assertContains(self.client.get(self.quiz.get_absolute_url() + "?done=1"), "Your result is saved.")
        self.assertEqual(Attempt.objects.get(user=self.member, activity=self.quiz).tries, 1)

    def test_applicant_cannot_unlock_before_acceptance(self):
        """Results are saved for accepted participants only (decision of 20 Dec 2026)."""
        self.client.force_login(self.pending)
        self.run_quiz(right=10)
        self.assertClosed()
        self.assertContains(self.client.get(self.topic.get_absolute_url()), "accepted you into the pilot group")

    def test_one_learners_result_does_not_open_it_for_another(self):
        record_completion(self.member, self.quiz, 10, 10)
        other = complete_registration(User.objects.create_user(
            email="o@example.org", password="x-pass-1234", display_name="O",
            application_status=User.Application.ACCEPTED))
        self.assertIsNone(lock_for(self.member, self.topic))
        self.assertEqual(lock_for(other, self.topic), QUIZ)

    def test_team_opens_everything(self):
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(self.lesson.get_absolute_url()), "SECRET BODY")

    def test_an_unpublished_quiz_does_not_block(self):
        Activity.objects.filter(pk=self.quiz.pk).update(is_published=False)
        self.topic.refresh_from_db()
        self.assertIsNone(lock_for(self.member, self.topic))
        self.assertEqual(lock_for(self.client.get("/en/").wsgi_request.user, self.topic), JOIN)

    def test_impossible_requirements_are_refused_and_the_quiz_cannot_be_deleted(self):
        self.topic.required_quiz = self.inner_quiz
        self.assertRaises(ValidationError, self.topic.clean)
        self.easy_topic.required_quiz = self.inner_quiz  # which is behind this very topic's quiz
        self.assertRaises(ValidationError, self.easy_topic.clean)
        self.assertRaises(ProtectedError, self.quiz.delete)

    def test_home_shows_the_lock_and_never_continues_into_it(self):
        self.client.force_login(self.member)
        for a in Activity.objects.exclude(track=self.topic):
            record_completion(self.member, a, 0, 10 if a == self.quiz else 0)
        r = self.client.get("/en/my-path/")
        self.assertIsNone(r.context["resume"])
        self.assertNotEqual(r.context["lead"]["track"], self.topic)
        self.assertContains(self.client.get(f"/en/my-path/{self.topic.category}/"), "Opens when you pass the quiz “Harder quiz”")
        summary = learning_summary(self.member)
        n = Track.objects.count()  # this topic and the job course's final are the two closed ones
        self.assertEqual((summary["courses"], summary["courses_completed"], summary["courses_open"]), (n, n - 1, n - 2))

    def test_seeding_again_keeps_the_teams_level_and_required_quiz(self):
        Track.objects.filter(slug="digital-confidence").update(level=self.advanced, required_quiz=self.quiz)
        call_command("seed_content", verbosity=0)
        track = Track.objects.get(slug="digital-confidence")
        self.assertEqual((track.level, track.required_quiz), (self.advanced, self.quiz))
