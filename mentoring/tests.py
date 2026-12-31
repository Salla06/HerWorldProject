"""Mentor request, certificate and Connect page (project lead's spec, built 21 Dec 2026)."""
import re
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from surveys.testing import complete_registration
from certificates.models import Certificate
from learning.models import Activity, Attempt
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


class AcademyCertificateTests(TestCase):
    """The second certificate, next to the first one (owner's decision, 30 Dec 2026)."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.user = complete_registration(User.objects.create_user(
            email="academy@example.org", password="apricot-river-7", display_name="Lusine",
            application_status=User.Application.ACCEPTED))
        cls.final = Activity.objects.get(slug="academy-final-quiz")
        for a in Activity.objects.filter(track__counts_for_academy=True).exclude(pk=cls.final.pk):
            Attempt.objects.create(user=cls.user, activity=a, total=4, completed_at=timezone.now())

    def claim(self):
        return self.client.post("/en/certificate/academy/", {
            "academy-name": "Lusine Hakobyan", "academy-name_in_armenian": "Լուսինե Հակոբյան"}, follow=True)

    def test_only_the_final_quiz_must_be_passed(self):
        self.client.force_login(self.user)
        Attempt.objects.create(user=self.user, activity=self.final, score=5, total=8, completed_at=timezone.now())
        self.claim()
        self.assertFalse(Certificate.objects.exists())
        passed = timezone.now()
        Attempt.objects.filter(activity=self.final).update(score=8, passed_at=passed)
        self.assertContains(self.claim(), "Lusine Hakobyan")
        cert = Certificate.objects.get()
        self.assertEqual((cert.kind, cert.name_in_armenian), ("academy", "Լուսինե Հակոբյան"))
        self.assertEqual(cert.issued_on, timezone.localdate(passed))
        self.claim()
        self.assertEqual(Certificate.objects.count(), 1)

    def test_it_does_not_replace_or_unlock_the_first_certificate(self):
        self.client.force_login(self.user)
        Certificate.objects.create(user=self.user, kind="academy", name_on_certificate="Lusine Hakobyan")
        r = self.client.get("/en/certificate/")
        self.assertIsNone(r.context["cert"])
        self.assertFalse(r.context["ready"])

    def test_check_page_names_the_course_and_only_the_first_name(self):
        cert = Certificate.objects.create(user=self.user, kind="academy", name_on_certificate="Lusine Hakobyan")
        r = self.client.get(f"/en/certificate/check/{cert.code}/")
        self.assertContains(r, "Lusine completed the HERworld Academy course")
        self.assertContains(r, "Write a CV for an Armenian employer")
        self.assertNotContains(r, "Hakobyan")

    def test_pdf(self):
        cert = Certificate.objects.create(user=self.user, kind="academy", name_on_certificate="Lusine Hakobyan")
        self.client.force_login(self.user)
        r = self.client.get(f"/ru/certificate/pdf/{cert.code}/")
        self.assertEqual(r["Content-Type"], "application/pdf")

    def test_the_longest_names_stay_on_one_page(self):
        cert = Certificate.objects.create(user=self.user, kind="academy", name_on_certificate="Anna Maria " * 10,
                                          name_in_armenian="Աննա Մարիա " * 10)
        self.client.force_login(self.user)
        with mock.patch("weasyprint.HTML.write_pdf", autospec=True, return_value=b"%PDF") as write:
            self.client.get(f"/en/certificate/pdf/{cert.code}/")
        document = write.call_args.args[0].render()
        self.assertEqual(len(document.pages), 1)

    def test_every_file_the_pdf_uses_exists(self):
        """WeasyPrint skips a missing font or picture without an error."""
        html = (settings.BASE_DIR / "templates/certificates/pdf_academy.html").read_text(encoding="utf-8")
        fonts = re.findall(r"fonts_dir }}/([\w-]+\.woff2)", html)
        self.assertTrue(fonts)
        for name in fonts:
            self.assertTrue((settings.BASE_DIR / "static/fonts" / name).exists(), name)
        self.assertTrue((settings.BASE_DIR / "static/img/herworld-wordmark.png").exists())

