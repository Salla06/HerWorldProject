"""The team can read survey answers in the admin and export them anonymously."""
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase

from accounts.models import User
from surveys.models import Survey, SurveyAnswer, SurveyResponse


class SurveyAnswersForTheTeamTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.survey = Survey.objects.get(kind=Survey.Kind.SATISFACTION)
        cls.learner = User.objects.create_user(email="l@example.org", password="x-pass-1234",
                                               display_name="Lilit", cohort="Pilot 1")
        cls.response = SurveyResponse.objects.create(survey=cls.survey, user=cls.learner)
        values = {"scale": "5", "yesno": "yes", "text": "More Armenian practice, please"}
        for q in cls.survey.questions.all():
            SurveyAnswer.objects.create(response=cls.response, question=q, value=values[q.kind])

        def staff(email, group):
            u = User.objects.create_user(email=email, password="team-pass-123", display_name=group,
                                         is_staff=True, role=User.Role.FACILITATOR)
            u.groups.add(Group.objects.get(name=group))
            return u
        cls.facilitator = staff("fac@example.org", "Facilitators")
        cls.editor = staff("ed@example.org", "Content editors")

    def test_facilitator_reads_every_answer_including_free_text(self):
        self.client.force_login(self.facilitator)
        r = self.client.get(f"/admin/surveys/surveyresponse/{self.response.pk}/change/")
        self.assertContains(r, "More Armenian practice, please")
        self.assertContains(r, "Yes")
        self.assertNotContains(r, 'name="answers-0-value"')  # read-only, nothing to edit

    def test_export_is_anonymous_and_has_one_column_per_question(self):
        self.client.force_login(self.facilitator)
        r = self.client.post("/admin/surveys/surveyresponse/", {"action": "export_answers",
                                                                "_selected_action": [self.response.pk]})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        lines = r.content.decode("utf-8-sig").splitlines()
        header, row = lines[0].split(","), lines[1].split(",")
        codes = list(self.survey.questions.values_list("code", flat=True))
        self.assertEqual(header, ["survey", "participant_id", "cohort", "answered_on"] + codes)
        self.assertEqual(row[1], str(self.learner.public_id))
        self.assertIn("More Armenian practice, please", lines[1])
        self.assertNotIn("Lilit", r.content.decode())
        self.assertNotIn("l@example.org", r.content.decode())

    def test_content_editors_cannot_see_or_export_answers(self):
        self.client.force_login(self.editor)
        r = self.client.get(f"/admin/surveys/surveyresponse/{self.response.pk}/change/")
        self.assertEqual(r.status_code, 403)
        r = self.client.post("/admin/surveys/surveyresponse/", {"action": "export_answers",
                                                                "_selected_action": [self.response.pk]})
        self.assertNotEqual(r.get("Content-Type"), "text/csv; charset=utf-8")
