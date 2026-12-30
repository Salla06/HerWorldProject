"""Mentor request, certificate and Connect page (project lead's spec, built 21 Dec 2026)."""
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from surveys.testing import complete_registration
from certificates.models import Certificate
from learning.models import Attempt
from learning.progress import certificate_activities

from .models import MentorRequest


class FinishedLearnerMixin:
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.done = complete_registration(User.objects.create_user(email="lusine@example.com", password="apricot-river-7",
                                            display_name="Lusine", application_status=User.Application.ACCEPTED))
        cls.halfway = complete_registration(User.objects.create_user(email="ani@example.com", password="apricot-river-7",
                                               display_name="Ani", application_status=User.Application.ACCEPTED))
        when = timezone.make_aware(timezone.datetime(2026, 12, 10, 12, 0))
        for i, activity in enumerate(certificate_activities()):
            Attempt.objects.create(user=cls.done, activity=activity, completed_at=when + timezone.timedelta(days=i))
        Attempt.objects.create(user=cls.halfway, activity=certificate_activities().first(), completed_at=when)


class MentorRequestTests(FinishedLearnerMixin, TestCase):
    def test_locked_until_the_three_activities_are_done(self):
        self.client.force_login(self.halfway)
        r = self.client.get("/en/mentor/")
        self.assertContains(r, "to unlock your certificate and ask for a consultation")
        self.assertContains(r, "Completed activities: 1 of 3")
        self.client.post("/en/mentor/", {"role": "hr"})
        self.assertFalse(MentorRequest.objects.exists())

    def test_sending_the_form_stores_the_request_for_the_team(self):
        self.client.force_login(self.done)
        r = self.client.get("/en/mentor/")
        self.assertContains(r, 'name="role"', count=3)
        self.assertContains(r, "Social worker")
        self.assertContains(r, 'name="message"')
        self.assertNotContains(r, "Open Instagram")
        r = self.client.post("/en/mentor/", {"role": "social_worker", "message": "  Mornings are best.  "}, follow=True)
        req = MentorRequest.objects.get(user=self.done)
        self.assertEqual((req.topic, req.preferred_contact, req.message, req.status),
                         ("social_worker", "email", "Mornings are best.", "new"))
        self.assertContains(r, "Your request has been sent. The team will reply by email.")
        self.assertContains(r, "The team will reply by email to lusine@example.com")
        self.assertContains(r, "Update my request")

    def test_message_is_optional_and_limited(self):
        self.client.force_login(self.done)
        self.client.post("/en/mentor/", {"role": "hr", "message": "x" * 1001})
        self.assertFalse(MentorRequest.objects.exists())
        self.client.post("/en/mentor/", {"role": "hr"})
        self.assertEqual(MentorRequest.objects.get(user=self.done).message, "")

    def test_changing_a_new_request_updates_the_same_record(self):
        self.client.force_login(self.done)
        self.client.post("/en/mentor/", {"role": "hr"})
        self.client.post("/en/mentor/", {"role": "teacher", "message": "Evenings"})
        self.assertEqual(list(MentorRequest.objects.values_list("topic", "message")), [("teacher", "Evenings")])

    def test_request_is_read_only_once_a_mentor_is_assigned(self):
        self.client.force_login(self.done)
        self.client.post("/en/mentor/", {"role": "hr", "message": "Evenings"})
        MentorRequest.objects.update(status=MentorRequest.Status.MATCHED)
        r = self.client.get("/en/mentor/")
        self.assertNotContains(r, 'name="role"')
        self.assertContains(r, "Evenings")
        self.client.post("/en/mentor/", {"role": "teacher"})
        self.assertEqual(MentorRequest.objects.get().topic, "hr")

    def test_unknown_role_is_refused(self):
        self.client.force_login(self.done)
        r = self.client.post("/en/mentor/", {"role": "cv"})
        self.assertFalse(MentorRequest.objects.exists())
        self.assertContains(r, "Choose who you would like to speak with.")

    def test_team_sees_the_request_with_a_reply_link(self):
        self.client.force_login(self.done)
        self.client.post("/en/mentor/", {"role": "hr", "message": "Evenings"})
        admin = User.objects.create_superuser(email="team@example.com", password="apricot-river-7",
                                              display_name="Team")
        self.client.force_login(admin)
        r = self.client.get(f"/admin/mentoring/mentorrequest/{MentorRequest.objects.get().pk}/change/")
        self.assertContains(r, "mailto:lusine@example.com")
        self.assertContains(r, "Evenings")


class CertificateTests(FinishedLearnerMixin, TestCase):
    def test_certificate_carries_the_completion_date(self):
        self.client.force_login(self.done)
        self.client.post("/en/certificate/", {"name": "Lusine Hakobyan"})
        cert = Certificate.objects.get(user=self.done)
        self.assertEqual(cert.issued_on, timezone.datetime(2026, 12, 12).date())
        r = self.client.get("/en/certificate/")
        self.assertContains(r, "Completed on 12.12.2026")
        self.assertContains(r, "Ask for a consultation")

    def test_locked_certificate_page_explains_the_rule(self):
        self.client.force_login(self.halfway)
        r = self.client.get("/en/certificate/")
        self.assertContains(r, "to unlock your certificate and ask for a consultation")
        self.client.post("/en/certificate/", {"name": "Ani"})
        self.assertFalse(Certificate.objects.exists())


class ContactPageInstagramTests(TestCase):
    """The Instagram messages (formerly the Connect page) now sit on "Contact us" (21 Dec 2026)."""

    def test_public_page_with_three_editable_messages(self):
        r = self.client.get("/en/contact/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "<textarea", count=4)  # 3 Instagram messages + the message form
        self.assertContains(r, "When does the next HERworld group start")
        self.assertContains(r, "Never send a login key, identity document or bank details")
        self.assertContains(r, 'rel="noopener noreferrer"')
