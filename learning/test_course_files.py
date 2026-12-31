"""Private course files (admin upload) and the team's preview of drafts."""
import copy
import importlib
import json

from django.apps import apps
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from surveys.testing import complete_registration

from .course_files import CourseFileError, import_courses
from .models import Activity, Attempt, Track


def t(text):
    return {"en": text, "ru": f"{text} (ru)", "hy": f"{text} (hy)"}


def course(slug="sample-course"):
    """An invented course: real ones are private and never in this public repository."""
    return {
        "slug": slug, "category": "social", "level": "introductory", "order": 50, "icon": "🌱",
        "title": t("Sample course"), "summary": t("A sample."),
        "activities": [
            {"slug": f"{slug}-1", "kind": "lesson", "title": t("Sample lesson"), "minutes": 5, "body": t("Read this.")},
            {"slug": f"{slug}-quiz", "kind": "quiz", "level": "beginner-quiz", "title": t("Sample quiz"), "minutes": 5,
             "questions": [{"prompt": t("Which one?"), "explanation": t("Because."),
                            "choices": [t("This"), t("That")], "correct": 1}]},
        ]}


class CourseFileTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)

    def test_course_is_created_as_a_draft_outside_the_certificates(self):
        (track,), skipped = import_courses({"courses": [{**course(), "academy": True, "required_quiz": "rights-quiz"}]})
        self.assertEqual(skipped, [])
        self.assertFalse(track.is_published or track.required_for_certificate or track.counts_for_academy)
        self.assertIsNone(track.required_quiz)
        self.assertEqual(track.title_hy, "Sample course (hy)")
        lesson, quiz = track.activities.all()
        self.assertFalse(lesson.counts_for_certificate or quiz.counts_for_certificate)
        self.assertEqual(quiz.pass_percent, 75)
        self.assertEqual([c.is_correct for c in quiz.questions.get().choices.all()], [False, True])

    def test_existing_courses_are_protected(self):
        data = {"courses": [course()]}
        (track,), _ = import_courses(data)
        data["courses"][0]["title"] = t("New title")
        self.assertEqual(import_courses(data), ([], [("Sample course", "already on the site")]))
        (track,), _ = import_courses(data, replace_drafts=True)
        self.assertEqual(track.title_en, "New title")

        user = User.objects.create_user(email="a@example.com", password="apricot-river-7")
        attempt = Attempt.objects.create(user=user, activity=track.activities.first())
        self.assertEqual(import_courses(data, True)[1][0][1], "learners already have results in it")
        attempt.delete()
        Track.objects.filter(slug="digital-confidence").update(required_quiz=track.activities.last())
        self.assertEqual(import_courses(data, True)[1][0][1], "another topic waits for its quiz")
        Track.objects.filter(pk=track.pk).update(is_published=True)
        self.assertEqual(import_courses(data, True)[1][0][1], "already published")

    def test_a_wrong_file_changes_nothing(self):
        def broken(change):
            data = {"courses": [course("good-course"), course()]}
            change(data["courses"][1])
            return data

        files = [
            [], {}, {"courses": []}, {"courses": ["text"]},
            broken(lambda c: c.pop("title")),
            broken(lambda c: c["title"].update(hy=" ")),
            broken(lambda c: c.update(slug="Not a slug")),
            broken(lambda c: c.update(slug="good-course")),
            broken(lambda c: c.update(category="career")),
            broken(lambda c: c.update(category=[])),
            broken(lambda c: c.update(level="unknown")),
            broken(lambda c: c.update(level=["introductory"])),
            broken(lambda c: c.update(order="first")),
            broken(lambda c: c.update(activities=[])),
            broken(lambda c: c["activities"][0].update(kind="minecraft")),
            broken(lambda c: c["activities"][0].update(slug="rights-quiz")),  # belongs to another topic
            broken(lambda c: c["activities"][1]["questions"][0].update(correct=2)),
            broken(lambda c: c["activities"][1]["questions"][0].update(correct=True)),
            broken(lambda c: c["activities"][1]["questions"][0].update(choices=[t("Only one")])),
            broken(lambda c: c["activities"][1]["questions"][0]["choices"].append(t("x" * 301))),
        ]
        before = Track.objects.count()
        for i, data in enumerate(files):
            with self.subTest(i), self.assertRaises(CourseFileError):
                import_courses(copy.deepcopy(data))
            self.assertEqual(Track.objects.count(), before)


class CourseUploadPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.editor = User.objects.create_user(email="editor@example.com", password="apricot-river-7", is_staff=True)
        cls.editor.groups.add(Group.objects.get(name="Content editors"))

    def setUp(self):
        self.url = reverse("admin:learning_track_import_file")

    def upload(self, content, **extra):
        return self.client.post(self.url, {"file": SimpleUploadedFile("courses.json", content), **extra}, follow=True)

    def test_an_editor_uploads_a_course(self):
        self.client.force_login(self.editor)
        self.assertContains(self.client.get(reverse("admin:learning_track_changelist")), self.url)
        self.assertContains(self.client.get(self.url), "Course file (.json)")
        r = self.upload(json.dumps({"courses": [course()]}).encode())
        self.assertContains(r, "Added as drafts: Sample course")
        self.assertFalse(Track.objects.get(slug="sample-course").is_published)
        self.assertContains(self.upload(json.dumps({"courses": [course()]}).encode()), "was left alone")

    def test_a_bad_file_is_explained(self):
        self.client.force_login(self.editor)
        self.assertContains(self.upload(b"\xff\x00"), "cannot be read")
        self.assertContains(self.upload(b"[" * 200000), "cannot be read")
        self.assertContains(self.upload(b'{"courses": [{"title": "<b>x</b>"}]}'), "Nothing was imported")

    def test_others_cannot_upload(self):
        helper = User.objects.create_user(email="helper@example.com", password="apricot-river-7", is_staff=True)
        helper.user_permissions.add(*Permission.objects.filter(codename__in=["view_track", "add_track"]))
        learner = complete_registration(User.objects.create_user(email="ani@example.com", password="apricot-river-7"))
        for user in (helper, learner, None):
            self.client.logout()
            if user:
                self.client.force_login(user)
            self.upload(json.dumps({"courses": [course()]}).encode())
            self.assertFalse(Track.objects.filter(slug="sample-course").exists())


class DraftPreviewTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        import_courses({"courses": [course()]})
        cls.pages = ["/en/learn/sample-course/", "/en/activity/sample-course-1/", "/en/activity/sample-course-quiz/"]
        cls.team = complete_registration(User.objects.create_user(
            email="team@example.com", password="apricot-river-7", display_name="Team", is_staff=True))
        cls.learner = complete_registration(User.objects.create_user(
            email="ani@example.com", password="apricot-river-7", display_name="Ani",
            application_status=User.Application.ACCEPTED))

    def test_only_the_team_opens_a_draft(self):
        for user in (None, self.learner):
            if user:
                self.client.force_login(user)
            for url in self.pages:
                self.assertEqual(self.client.get(url).status_code, 404, url)
        self.client.force_login(self.team)
        for url in self.pages:
            self.assertContains(self.client.get(url), "This page is not published")
        self.assertContains(self.client.get(self.pages[0]), self.pages[2])  # the outline lists the drafts too
        self.assertNotContains(self.client.get("/en/learn/womens-rights/"), "This page is not published")

    def test_drafts_stay_out_of_the_lists_for_the_team_too(self):
        self.client.force_login(self.team)
        for url in ("/en/learn/", "/sitemap.xml"):
            self.assertNotContains(self.client.get(url, follow=True), "sample-course")

    def test_a_preview_saves_nothing(self):
        self.client.force_login(self.team)
        for url in self.pages:
            self.client.get(url)
        quiz = Activity.objects.get(slug="sample-course-quiz")
        from .progress import record_completion, record_start
        self.assertIsNone(record_completion(self.team, quiz, 1, 1))
        self.assertIsNone(record_start(self.team, quiz))
        self.assertFalse(Attempt.objects.filter(activity__track__slug="sample-course").exists())


class LearningAreaMigrationTests(TestCase):

    def test_topics_move_to_the_four_areas(self):
        call_command("seed_content", verbosity=0)
        expected = dict(Track.objects.values_list("slug", "category"))
        old = {"digital-confidence": "digital", "life-in-armenia": "everyday", "useful-apps": "everyday",
               "a-day-in-herworld": "everyday", "womens-rights": "everyday"}
        for slug in expected:
            Track.objects.filter(slug=slug).update(category=old.get(slug, "career"))
        importlib.import_module("learning.migrations.0010_learning_areas").forwards(apps, None)
        self.assertEqual(dict(Track.objects.values_list("slug", "category")), expected)
