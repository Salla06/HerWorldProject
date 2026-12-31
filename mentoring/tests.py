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
from learning.models import Attempt, Track
from learning.progress import area_progress, certificate_progress, is_consultation_open
from learning.testing import COURSES, finish_course, finish_half_a_course, finish_one_course_per_area

from .models import MentorRequest


class FinishedLearnerMixin:
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.done = complete_registration(User.objects.create_user(email="lusine@example.com", password="apricot-river-7",
                                            display_name="Lusine", application_status=User.Application.ACCEPTED))
        cls.halfway = complete_registration(User.objects.create_user(email="ani@example.com", password="apricot-river-7",
                                               display_name="Ani", application_status=User.Application.ACCEPTED))
        for slug in COURSES.values():
            finish_half_a_course(cls.done, slug)
        finish_half_a_course(cls.halfway, "life-in-armenia")


class MentorRequestTests(FinishedLearnerMixin, TestCase):
    def test_locked_until_half_of_a_course_is_done_in_every_area(self):
        self.client.force_login(self.halfway)
        r = self.client.get("/en/mentor/")
        self.assertContains(r, "do half of one course in each of the four areas")
        self.assertContains(r, "Areas ready: 1 of 4")
        self.assertContains(r, "/en/learn/job-interview/")
        self.client.post("/en/mentor/", {"role": "hr"})
        self.assertFalse(MentorRequest.objects.exists())

    def test_what_half_of_a_course_means(self):
        """5 steps need 3, a course with only scenes needs its scenes, lessons-only topics never count."""
        rights = list(Track.objects.get(slug="womens-rights").activities.all())
        for slug in ("life-in-armenia", "job-interview", "a-day-in-herworld"):
            finish_half_a_course(self.halfway, slug)
        for step, opened in ((0, False), (1, False), (2, True)):
            Attempt.objects.create(user=self.halfway, activity=rights[step], completed_at=timezone.now())
            self.assertIs(is_consultation_open(self.halfway), opened)
        Attempt.objects.filter(user=self.halfway, activity__track__slug="a-day-in-herworld").delete()
        self.assertFalse(is_consultation_open(self.halfway))
        Attempt.objects.filter(user=self.halfway, activity__track__category="practical").delete()
        finish_course(self.halfway, "useful-apps")
        self.assertFalse(area_progress(self.halfway)[0]["halfway"])

    def test_steps_of_two_courses_are_not_added_up(self):
        for slug in ("life-in-armenia", "digital-confidence"):
            Track.objects.get(slug=slug).activities.create(kind="lesson", title="More", slug=f"{slug}-more")
        Attempt.objects.filter(user=self.halfway).delete()
        for slug in ("life-in-armenia", "digital-confidence"):
            Attempt.objects.create(user=self.halfway, activity=Track.objects.get(slug=slug).activities.first(),
                                   completed_at=timezone.now())
        self.assertFalse(area_progress(self.halfway)[0]["halfway"])  # 1 of 3 in each course
        self.client.force_login(self.halfway)
        self.assertContains(self.client.get("/en/mentor/"), "1 of 3 done", count=2)

    def test_a_request_already_sent_stays_open_to_her(self):
        MentorRequest.objects.create(user=self.halfway, topic="teacher", preferred_contact="email")
        self.client.force_login(self.halfway)
        self.assertContains(self.client.get("/en/mentor/"), "Update my request")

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


class CertificateTests(TestCase):
    """One certificate, for one finished course in each of the four areas (owner's decision, 31 Dec 2026)."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.user = complete_registration(User.objects.create_user(
            email="lusine@example.org", password="apricot-river-7", display_name="Lusine",
            application_status=User.Application.ACCEPTED))
        cls.first_day = timezone.make_aware(timezone.datetime(2026, 12, 10, 12, 0))

    def setUp(self):
        self.client.force_login(self.user)

    def claim(self):
        return self.client.post("/en/certificate/", {
            "name": "Lusine Hakobyan", "name_in_armenian": "Լուսինե Հակոբյան"}, follow=True)

    def done(self):
        return [row["category"] for row in area_progress(self.user) if row["done"]]

    def test_one_course_in_each_area_gives_one_certificate(self):
        finish_one_course_per_area(self.user, self.first_day)
        self.assertContains(self.claim(), "Completed on 13.12.2026")
        self.claim()
        cert = Certificate.objects.get()
        self.assertEqual((cert.kind, cert.name_in_armenian), ("areas", "Լուսինե Հակոբյան"))
        self.assertEqual(cert.issued_on, timezone.datetime(2026, 12, 13).date())
        r = self.client.get(f"/en/certificate/check/{cert.code}/")
        self.assertContains(r, "Lusine completed the HERworld programme")
        self.assertContains(r, "Personal Empowerment")
        self.assertNotContains(r, "Hakobyan")

    def test_three_areas_are_not_enough(self):
        finish_one_course_per_area(self.user)
        Attempt.objects.filter(activity__track__slug="womens-rights").delete()
        r = self.client.get("/en/certificate/")
        self.assertContains(r, "Areas finished: 3 of 4")
        self.assertContains(r, "/en/learn/womens-rights/")
        self.claim()
        self.assertFalse(Certificate.objects.exists())

    def test_two_courses_in_one_area_count_once(self):
        finish_course(self.user, "life-in-armenia", self.first_day)
        finish_course(self.user, "digital-confidence")
        self.assertEqual(certificate_progress(self.user), (1, 4))
        self.assertEqual(area_progress(self.user)[0]["course"].slug, "life-in-armenia")  # the first one

    def test_the_quiz_must_be_passed_and_the_lessons_read(self):
        finish_course(self.user, "life-in-armenia", right=5)  # the pass mark is 60%
        self.assertEqual(self.done(), [])
        finish_course(self.user, "life-in-armenia", right=6)
        self.assertEqual(self.done(), ["practical"])
        Attempt.objects.filter(activity__track__slug="life-in-armenia", activity__kind="lesson").delete()
        self.assertEqual(self.done(), [])

    def test_a_topic_with_lessons_only_does_not_count(self):
        finish_course(self.user, "useful-apps")
        row = area_progress(self.user)[0]
        self.assertFalse(row["done"])
        self.assertNotIn("useful-apps", [c["track"].slug for c in row["courses"]])

    def test_a_finished_course_still_counts_once_it_is_replaced(self):
        finish_course(self.user, "digital-confidence")
        Track.objects.filter(slug="digital-confidence").update(is_published=False)
        row = area_progress(self.user)[0]
        self.assertTrue(row["done"])
        self.assertNotIn("digital-confidence", [c["track"].slug for c in row["courses"]])

    def test_an_area_without_a_course_is_still_needed(self):
        finish_one_course_per_area(self.user)
        Attempt.objects.filter(activity__track__category="social").delete()
        Track.objects.filter(category="social").update(is_published=False)
        self.assertEqual(certificate_progress(self.user), (3, 4))
        self.assertContains(self.client.get("/en/certificate/"), "The first course is coming soon.")

    def test_only_accepted_participants_get_it(self):
        finish_one_course_per_area(self.user)
        User.objects.filter(pk=self.user.pk).update(application_status=User.Application.PENDING)
        self.claim()
        self.assertFalse(Certificate.objects.exists())

    def test_the_consultation_opens_before_the_certificate(self):
        for slug in COURSES.values():
            finish_half_a_course(self.user, slug)
        self.assertContains(self.client.get("/en/mentor/"), 'name="role"', count=3)
        r = self.client.get("/en/certificate/")
        self.assertContains(r, "Ask for a consultation")
        self.assertFalse(r.context["ready"])


class ContactPageInstagramTests(TestCase):
    """The Instagram messages (formerly the Connect page) now sit on "Contact us" (21 Dec 2026)."""

    def test_public_page_with_three_editable_messages(self):
        r = self.client.get("/en/contact/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "<textarea", count=4)  # 3 Instagram messages + the message form
        self.assertContains(r, "When does the next HERworld group start")
        self.assertContains(r, "Never send a login key, identity document or bank details")
        self.assertContains(r, 'rel="noopener noreferrer"')


class CertificateFilesTests(TestCase):
    """The PDFs, and the certificates given before 31 Dec 2026: they stay valid with their own text."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.user = complete_registration(User.objects.create_user(
            email="academy@example.org", password="apricot-river-7", display_name="Lusine",
            application_status=User.Application.ACCEPTED))

    def words(self, kind):
        """The text printed on a certificate of this kind."""
        cert = Certificate.objects.create(user=self.user, kind=kind, name_on_certificate="Lusine Hakobyan")
        self.client.force_login(self.user)
        with mock.patch("weasyprint.HTML", autospec=True) as html:
            html.return_value.write_pdf.return_value = b"%PDF"
            self.assertEqual(self.client.get(f"/en/certificate/pdf/{cert.code}/").status_code, 200)
        return html.call_args.kwargs["string"]

    def test_each_certificate_keeps_the_text_it_was_given_with(self):
        new, old, academy = self.words("areas"), self.words("pathway"), self.words("academy")
        self.assertIn("four learning areas", new)
        self.assertIn("չորս ուղղությունների", new)
        self.assertNotIn("CV writing", new)
        self.assertIn("citizenship practice", old)
        self.assertIn("CV writing", academy)
        self.assertNotIn("four learning areas", old + academy)

    def test_earlier_certificates_are_listed_and_do_not_give_the_new_one(self):
        for kind in ("pathway", "academy"):
            Certificate.objects.create(user=self.user, kind=kind, name_on_certificate="Lusine Hakobyan")
        self.client.force_login(self.user)
        r = self.client.get("/en/certificate/")
        self.assertContains(r, "Your earlier certificates")
        self.assertIsNone(r.context["cert"])
        self.assertFalse(r.context["ready"])
        for cert in r.context["older"]:
            self.assertContains(self.client.get(cert.get_verify_url()), "Valid certificate")

    def test_check_page_names_the_course_and_only_the_first_name(self):
        cert = Certificate.objects.create(user=self.user, kind="academy", name_on_certificate="Lusine Hakobyan")
        r = self.client.get(f"/en/certificate/check/{cert.code}/")
        self.assertContains(r, "Lusine completed the HERworld Academy course")
        self.assertContains(r, "Write a CV for an Armenian employer")
        self.assertNotContains(r, "Hakobyan")

    def test_pdf(self):
        cert = Certificate.objects.create(user=self.user, name_on_certificate="Lusine Hakobyan")
        self.client.force_login(self.user)
        r = self.client.get(f"/ru/certificate/pdf/{cert.code}/")
        self.assertEqual(r["Content-Type"], "application/pdf")

    def test_the_longest_names_stay_on_one_page(self):
        cert = Certificate.objects.create(user=self.user, name_on_certificate="Anna Maria " * 10,
                                          name_in_armenian="Աննա Մարիա " * 10)
        self.client.force_login(self.user)
        with mock.patch("weasyprint.HTML.write_pdf", autospec=True, return_value=b"%PDF") as write:
            self.client.get(f"/en/certificate/pdf/{cert.code}/")
        document = write.call_args.args[0].render()
        self.assertEqual(len(document.pages), 1)

    def test_every_file_the_pdf_uses_exists(self):
        """WeasyPrint skips a missing font or picture without an error."""
        html = (settings.BASE_DIR / "templates/certificates/pdf_bilingual.html").read_text(encoding="utf-8")
        fonts = re.findall(r"fonts_dir }}/([\w-]+\.woff2)", html)
        self.assertTrue(fonts)
        for name in fonts:
            self.assertTrue((settings.BASE_DIR / "static/fonts" / name).exists(), name)
        self.assertTrue((settings.BASE_DIR / "static/img/herworld-wordmark.png").exists())

