"""Mentor request, certificate and Connect page (project lead's spec, built 21 Dec 2026)."""
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from certificates.models import Certificate
from learning.models import Attempt
from learning.progress import certificate_activities

from .models import MentorRequest


class FinishedLearnerMixin:
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.done = User.objects.create_user(email="lusine@example.com", password="apricot-river-7",
                                            display_name="Lusine", application_status=User.Application.ACCEPTED)
        cls.halfway = User.objects.create_user(email="ani@example.com", password="apricot-river-7",
                                               display_name="Ani", application_status=User.Application.ACCEPTED)
        when = timezone.make_aware(timezone.datetime(2026, 12, 10, 12, 0))
        for i, activity in enumerate(certificate_activities()):
            Attempt.objects.create(user=cls.done, activity=activity, completed_at=when + timezone.timedelta(days=i))
        Attempt.objects.create(user=cls.halfway, activity=certificate_activities().first(), completed_at=when)


class MentorRequestTests(FinishedLearnerMixin, TestCase):
    def test_locked_until_the_three_activities_are_done(self):
        self.client.force_login(self.halfway)
        r = self.client.get("/en/mentor/")
        self.assertContains(r, "to unlock your certificate and request a mentor")
        self.assertContains(r, "Completed activities: 1 of 3")
        self.client.post("/en/mentor/", {"role": "hr"})
        self.assertFalse(MentorRequest.objects.exists())

    def test_choosing_a_specialist_keeps_a_record_and_prepares_the_message(self):
        self.client.force_login(self.done)
        r = self.client.get("/en/mentor/")
        self.assertContains(r, 'name="role"', count=3)
        self.assertContains(r, "Social worker")
        r = self.client.post("/en/mentor/", {"role": "social_worker"}, follow=True)
        req = MentorRequest.objects.get(user=self.done)
        self.assertEqual((req.topic, req.preferred_contact, req.message), ("social_worker", "instagram", ""))
        self.assertContains(r, "I’m Lusine. I completed HERworld")
        self.assertContains(r, "My preference is Social worker.")
        self.assertContains(r, "Open Instagram")

    def test_changing_the_specialist_updates_the_same_record(self):
        self.client.force_login(self.done)
        self.client.post("/en/mentor/", {"role": "hr"})
        self.client.post("/en/mentor/", {"role": "teacher"})
        self.assertEqual(list(MentorRequest.objects.values_list("topic", flat=True)), ["teacher"])

    def test_unknown_role_is_refused(self):
        self.client.force_login(self.done)
        self.client.post("/en/mentor/", {"role": "cv"})
        self.assertFalse(MentorRequest.objects.exists())


class CertificateTests(FinishedLearnerMixin, TestCase):
    def test_certificate_carries_the_completion_date(self):
        self.client.force_login(self.done)
        self.client.post("/en/certificate/", {"name": "Lusine Hakobyan"})
        cert = Certificate.objects.get(user=self.done)
        self.assertEqual(cert.issued_on, timezone.datetime(2026, 12, 12).date())
        r = self.client.get("/en/certificate/")
        self.assertContains(r, "Completed on 12.12.2026")
        self.assertContains(r, "Prepare mentor request")

    def test_locked_certificate_page_explains_the_rule(self):
        self.client.force_login(self.halfway)
        r = self.client.get("/en/certificate/")
        self.assertContains(r, "to unlock your certificate and request a mentor")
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
