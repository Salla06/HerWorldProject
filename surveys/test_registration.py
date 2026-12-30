"""The registration questionnaire is compulsory, and its totals are right (owner's brief, 30 Dec 2026)."""
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User

from .models import Survey, SurveyAnswer, SurveyQuestion, SurveyResponse
from .registration import registration_survey
from .stats import registration_results
from .testing import complete_registration, questionnaire_data

VALIDATED = ["conf_interview", "conf_paperwork", "conf_armenian", "conf_digital", "conf_network", "work_now"]


def make_user(email, **extra):
    extra.setdefault("email_verified_at", timezone.now())
    extra.setdefault("preferred_language", "en")
    return User.objects.create_user(email=email, password="apricot-river-7", display_name=email[0].upper(), **extra)


class CompulsoryQuestionnaireTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.survey = registration_survey()
        cls.url = "/en/survey/starting-questionnaire/"
        cls.ani = make_user("ani@example.org")

    def test_validated_questions_are_kept_and_two_device_questions_added(self):
        self.assertEqual([q.code for q in self.survey.questions.all()], VALIDATED + ["device_main", "computer_access"])
        self.assertFalse(self.survey.questions.filter(is_required=False).exists())

    def test_every_page_leads_to_it_until_answered(self):
        self.client.force_login(self.ani)
        for page in ("/en/", "/en/my-path/", "/en/account/", "/en/guides/", "/en/certificate/", "/en/mentor/",
                     "/en/learn/life-in-armenia/", "/en/activity/civic-basics-quiz/", "/en/survey/your-opinion/"):
            r = self.client.get(page)
            self.assertEqual(r.status_code, 302, page)
            self.assertTrue(r["Location"].startswith(self.url), page)
        r = self.client.post("/en/activity/armenia-at-a-glance/done/")
        self.assertTrue(r["Location"].startswith(self.url))

    def test_password_login_is_no_way_round(self):
        r = self.client.post("/en/login/", {"identifier": "ani@example.org", "password": "apricot-river-7"}, follow=True)
        self.assertContains(r, "Last step of your registration")

    def test_she_can_still_leave_and_use_her_data_rights(self):
        self.client.force_login(self.ani)
        for page in ("/en/privacy/", "/en/contact/", "/en/account/my-data/", "/en/account/delete/"):
            self.assertEqual(self.client.get(page).status_code, 200, page)
        self.client.post("/en/logout/")
        self.assertEqual(self.client.get("/en/").status_code, 200)

    def test_each_question_must_be_answered(self):
        self.client.force_login(self.ani)
        r = self.client.post(self.url, {})
        self.assertContains(r, "Some questions still need an answer.")
        full = questionnaire_data(self.survey)
        for name in full:
            self.client.post(self.url, {k: v for k, v in full.items() if k != name})
            self.client.post(self.url, {**full, name: "made-up"})
        self.assertFalse(SurveyResponse.objects.exists())

    def test_answers_are_saved_for_her_and_she_goes_on(self):
        self.client.force_login(self.ani)
        r = self.client.get("/en/guides/")
        form = self.client.get(r["Location"])
        data = {**questionnaire_data(self.survey, device_main="phone", computer_access="no"),
                "next": form.context["next"]}
        r = self.client.post(self.url, data, follow=True)
        self.assertEqual(r.request["PATH_INFO"], "/en/guides/")
        self.assertContains(r, "Your application is now with the HERworld team.")
        answers = {a.question.code: a.value for a in SurveyAnswer.objects.filter(response__user=self.ani)}
        self.assertEqual(len(answers), 8)
        self.assertEqual((answers["device_main"], answers["computer_access"]), ("phone", "no"))
        self.client.post(self.url, data)
        self.assertEqual(SurveyResponse.objects.count(), 1)

    def test_off_site_next_is_ignored(self):
        self.client.force_login(self.ani)
        r = self.client.post(self.url, {**questionnaire_data(self.survey), "next": "https://evil.example/"})
        self.assertEqual(r["Location"], "/en/my-path/")

    def test_team_and_mentors_are_not_asked(self):
        for user in (make_user("fac@example.org", role=User.Role.FACILITATOR, is_staff=True),
                     make_user("m@example.org", role=User.Role.MENTOR)):
            self.client.force_login(user)
            self.assertEqual(self.client.get("/en/my-path/").status_code, 200)

    def test_application_reaches_the_team_only_when_finished(self):
        fac = make_user("fac@example.org", role=User.Role.FACILITATOR, is_staff=True)
        fac.groups.add(Group.objects.get(name="Facilitators"))
        self.client.force_login(fac)
        self.assertNotContains(self.client.get("/admin/accounts/pilotapplication/"), "ani@example.org")
        complete_registration(self.ani)
        self.assertContains(self.client.get("/admin/accounts/pilotapplication/"), "ani@example.org")

    def test_other_surveys_stay_optional(self):
        complete_registration(self.ani)
        self.client.force_login(self.ani)
        self.client.post("/en/survey/your-opinion/", {})
        self.assertTrue(SurveyResponse.objects.filter(user=self.ani, survey__slug="your-opinion").exists())

    def test_seeding_again_adds_missing_questions_without_losing_answers(self):
        complete_registration(self.ani)
        self.survey.questions.filter(code="computer_access").delete()
        call_command("seed_content", verbosity=0)
        self.assertEqual(self.survey.questions.count(), 8)
        self.assertEqual(SurveyAnswer.objects.filter(response__user=self.ani).count(), 7)


class DashboardFiguresTests(TestCase):
    """The figures count each learner once, and never the team."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        from learning.models import Activity
        from learning.progress import record_completion, record_start
        accepted = {"application_status": User.Application.ACCEPTED}
        cls.a = complete_registration(make_user("a@example.org", **accepted), conf_interview="2")
        cls.b = complete_registration(make_user("b@example.org", **accepted), conf_interview="4", device_main="computer")
        cls.c = complete_registration(make_user("c@example.org"), conf_interview="5", computer_access="no")  # pending
        cls.unfinished = make_user("d@example.org")
        cls.team = make_user("t@example.org", role=User.Role.FACILITATOR, is_staff=True)
        cls.team.groups.add(Group.objects.get(name="Facilitators"))
        cls.editor = make_user("e@example.org", role=User.Role.FACILITATOR, is_staff=True)
        cls.editor.groups.add(Group.objects.get(name="Content editors"))
        complete_registration(cls.team)
        cls.quiz = Activity.objects.get(slug="civic-basics-quiz")
        record_completion(cls.a, cls.quiz, 1, 3, finished_run=True)
        record_completion(cls.a, cls.quiz, 3, 3, finished_run=True)
        record_completion(cls.team, cls.quiz, 3, 3, finished_run=True)
        record_start(cls.b, cls.quiz)

        def answer(user, kind, value):
            survey = Survey.objects.get(kind=kind)
            r = SurveyResponse.objects.create(survey=survey, user=user)
            for q in survey.questions.filter(kind=SurveyQuestion.Kind.SCALE):
                SurveyAnswer.objects.create(response=r, question=q, value=value)
        answer(cls.a, "endline", "5")
        answer(cls.a, "satisfaction", "5")
        answer(cls.b, "satisfaction", "2")
        answer(cls.team, "satisfaction", "5")

    def metrics(self):
        from core.views import pilot_metrics
        return pilot_metrics()

    def test_questionnaire_totals(self):
        r = registration_results()
        self.assertEqual(r["n_responses"], 3)
        by_code = {q["code"]: q for q in r["questions"]}
        self.assertEqual({o["label"]: o["n"] for o in by_code["conf_interview"]["options"]},
                         {"1": 0, "2": 1, "3": 0, "4": 1, "5": 1})
        self.assertEqual({str(d["label"]): (d["yes"], d["no"]) for d in r["devices"]},
                         {"Phone": (1, 1), "Computer": (1, 0)})

    def test_activity_quiz_and_start_figures(self):
        m = self.metrics()
        self.assertEqual(m["n_started"], 2)  # b only opened the quiz
        self.assertEqual(next(a.n_done for a in m["activities"] if a.pk == self.quiz.pk), 1)
        row = next(r for r in m["quizzes"] if r["quiz"].pk == self.quiz.pk)
        self.assertEqual((row["n_done"], row["n_passed"], row["mean_score"], row["mean_tries"]), (1, 1, 100, 2))
        self.assertEqual((m["n_pending"], m["n_unanswered"]), (1, 1))

    def test_satisfaction_counts_women_and_confidence_compares_the_same_women(self):
        m = self.metrics()
        self.assertEqual((m["satisfaction_pct"], m["n_satisfaction"]), (50, 2))
        row = next(c for c in m["confidence"] if c["code"] == "conf_interview")
        self.assertEqual((row["baseline"], row["n_base"], row["endline"], row["change"], row["n_both"]), (3, 2, 5, 3, 1))

    def test_answers_are_for_facilitators_not_content_editors(self):
        self.client.force_login(self.team)
        r = self.client.get("/team/dashboard/")
        self.assertContains(r, "Main device and access to a computer")
        link = self.client.get("/admin/surveys/surveyresponse/?survey__kind__exact=baseline")
        self.assertContains(link, "c@example.org"[0].upper())
        self.client.force_login(self.editor)
        r = self.client.get("/team/dashboard/")
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Registration questionnaire")

    def test_export_has_progress_columns(self):
        self.client.force_login(self.team)
        rows = [line.split(",") for line in
                self.client.get("/team/export.csv").content.decode("utf-8-sig").splitlines()]
        head = rows[0]
        self.assertEqual(len(rows), 5)  # four learners, no team account
        row = next(r for r in rows if r[0] == str(self.a.public_id))
        self.assertEqual([row[head.index(c)] for c in ("quizzes_completed", "quizzes_passed", "quiz_attempts")],
                         ["1", "1", "2"])
