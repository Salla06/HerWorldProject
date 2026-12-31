"""Quiz rules and the "My path" activity list (project lead's spec, 19 Dec 2026; built 20 Dec 2026)."""
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import translation

from accounts.models import User
from surveys.testing import complete_registration

from .models import Activity, Attempt, Level, Question, Track
from .pathways import DESCRIPTIONS
from .progress import record_completion
from .pictures import DRAWN, course_picture
from .town import CERTIFICATE, DARK, DONE, SIGNS, house


class QuizRulesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.quiz = Activity.objects.get(slug="civic-basics-quiz")
        cls.questions = list(cls.quiz.questions.prefetch_related("choices"))
        cls.member = complete_registration(User.objects.create_user(
            email="ani@example.com", password="apricot-river-7", display_name="Ani", goals="citizenship",
            application_status=User.Application.ACCEPTED))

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
        self.assertContains(path, "Areas finished: 0 of 4")

        r = self.finish()
        self.assertContains(r, "Your result is saved.")
        attempt = Attempt.objects.get(user=self.member, activity=self.quiz)
        self.assertEqual((attempt.score, attempt.total), (3, 3))
        self.assertIsNotNone(attempt.completed_at)

        path = self.client.get("/en/my-path/")
        self.assertContains(path, "Areas finished: 0 of 4")  # the course also has a lesson to read
        self.assertNotEqual(path.context["resume"]["next"], self.quiz)

    def test_retake_never_erases_credit(self):
        self.client.force_login(self.member)
        self.finish()
        self.client.get(self.url + "?q=1&restart=1")
        self.client.post(self.url + "?q=1", {"choice": self.wrong(1).id})
        attempt = Attempt.objects.get(user=self.member, activity=self.quiz)
        self.assertIsNotNone(attempt.completed_at)
        self.assertEqual(attempt.score, 3)

    def test_pending_applicant_practises_without_saving(self):
        pending = complete_registration(User.objects.create_user(email="new@example.com", password="apricot-river-7",
                                           display_name="New", goals="work"))
        self.client.force_login(pending)
        r = self.finish()
        self.assertContains(r, "until the team accepts you into the pilot")
        self.assertFalse(Attempt.objects.filter(user=pending).exists())

    def test_three_activities_open_the_consultation_and_lessons_do_not(self):
        path_slugs = {a.slug for a in Activity.objects.filter(counts_for_certificate=True)}
        self.assertIn("civic-basics-quiz", path_slugs)
        self.assertIn("interview-practice", path_slugs)
        self.assertNotIn("armenia-at-a-glance", path_slugs)
        self.assertNotIn("your-story-with-examples", path_slugs)


class SceneRulesTests(TestCase):
    """The project lead's simulation: 4 scenes, only A goes on at the ticket machine, every reply elsewhere."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.sim = Activity.objects.get(slug="everyday-conversations")
        cls.scenes = list(cls.sim.questions.prefetch_related("choices"))
        cls.member = complete_registration(User.objects.create_user(
            email="mari@example.com", password="apricot-river-7", display_name="Mari", goals="everyday",
            application_status=User.Application.ACCEPTED))

    def setUp(self):
        translation.activate("en")
        self.addCleanup(translation.deactivate)
        self.url = self.sim.get_absolute_url()

    def choices(self, n):
        return list(self.scenes[n - 1].choices.all())

    def test_seeded_scenes_follow_the_lead(self):
        self.assertEqual(len(self.scenes), 4)
        advancing = [[c.is_correct for c in s.choices.all()] for s in self.scenes]
        self.assertEqual(advancing[0], [True, False, False, False])  # kiosk: only A goes on
        for row in advancing[1:]:
            self.assertEqual(row, [True] * 4)
        for s in self.scenes:
            self.assertTrue(s.scene_title and s.image_alt)

    def test_intro_offers_browser_and_minecraft(self):
        r = self.client.get(self.url)
        self.assertContains(r, "Practise in my browser")
        self.assertContains(r, "Join a Minecraft Education session")
        self.assertContains(r, self.sim.notice)

    def test_kiosk_wrong_option_keeps_options_open(self):
        self.client.get(self.url + "?s=1&restart=1")
        b = self.choices(1)[1]
        r = self.client.post(self.url + "?s=1", {"choice": b.id})
        self.assertContains(r, b.feedback)
        self.assertContains(r, f'id="reply-{b.id}"')
        self.assertNotContains(r, "disabled")
        self.assertNotContains(r, "Next scene")
        r = self.client.get(self.url + "?s=2")
        self.assertRedirects(r, self.url + "?s=1", fetch_redirect_response=False)

    def test_clarification_at_kiosk_is_answered_not_penalised(self):
        self.client.get(self.url + "?s=1&restart=1")
        d = self.choices(1)[3]
        r = self.client.post(self.url + "?s=1", {"choice": d.id})
        self.assertContains(r, "Passport replacement")
        self.assertContains(r, "feedback try")

    def test_every_reply_goes_on_after_the_kiosk(self):
        self.client.get(self.url + "?s=1&restart=1")
        self.client.post(self.url + "?s=1", {"choice": self.choices(1)[0].id})
        r = self.client.post(self.url + "?s=2", {"choice": self.choices(2)[3].id})
        self.assertContains(r, "Next scene")
        self.assertContains(r, "Try another reply")
        self.assertContains(r, "disabled")
        # "Try another reply" shows the options again and keeps her place.
        r = self.client.get(self.url + "?s=2")
        self.assertNotContains(r, "disabled")
        self.assertContains(r, "Next scene")

    def finish(self):
        self.client.get(self.url + "?s=1&restart=1")
        for n in range(1, 5):
            self.client.post(f"{self.url}?s={n}", {"choice": self.choices(n)[0].id})
        return self.client.get(self.url + "?done=1")

    def test_participant_completion_is_saved_once_and_counts(self):
        self.client.force_login(self.member)
        r = self.finish()
        self.assertContains(r, "You finished all four scenes.")
        self.assertContains(r, "Your result is saved.")
        self.assertContains(r, "Check my progress")
        self.assertEqual(Attempt.objects.filter(user=self.member, activity=self.sim).count(), 1)
        self.assertContains(self.client.get("/en/my-path/"), "Areas finished: 1 of 4")  # Minecraft is not needed

    def test_visitor_practises_without_saving(self):
        r = self.finish()
        self.assertContains(r, "Practice complete. This result won")
        self.assertFalse(Attempt.objects.exists())

    def test_finish_before_the_end_goes_back_to_the_open_scene(self):
        self.client.get(self.url + "?s=1&restart=1")
        self.client.post(self.url + "?s=1", {"choice": self.choices(1)[0].id})
        r = self.client.get(self.url + "?done=1")
        self.assertRedirects(r, self.url + "?s=2", fetch_redirect_response=False)

    def test_reseeding_keeps_uploaded_pictures(self):
        scene = self.scenes[0]
        Question.objects.filter(pk=scene.pk).update(image="scenes/kiosk.png")
        call_command("seed_content", verbosity=0)
        self.assertEqual(Question.objects.get(pk=scene.pk).image.name, "scenes/kiosk.png")


class MinecraftDescriptionTests(TestCase):
    """The Minecraft world has three places and none of the website's shop or printer scenes."""

    PLACES = {
        "en": ["administrative office", "interview preparation", "career advising"],
        "ru": ["административный офис", "собеседованию", "карьерная консультация"],
        "hy": ["վարչական գրասենյակ", "հարցազրույցի նախապատրաստ", "կարիերայի խորհրդատվ"],
    }
    NOT_THERE = ["shop", "street", "магазин", "улиц", "խանութ", "փողոց"]

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.member = complete_registration(User.objects.create_user(
            email="ani@example.com", password="apricot-river-7", display_name="Ani", goals="everyday",
            application_status=User.Application.ACCEPTED))

    def setUp(self):
        self.addCleanup(translation.deactivate)
        self.client.force_login(self.member)

    def test_page_and_home_card_name_the_three_places(self):
        for lang, places in self.PLACES.items():
            with self.subTest(lang=lang), translation.override(lang):
                activity = Activity.objects.get(kind=Activity.Kind.MINECRAFT)
                page = self.client.get(activity.get_absolute_url())
                home = self.client.get(reverse("learning:path"))
                for place in places:
                    self.assertContains(page, place)
                    self.assertContains(home, place)
                text = f"{activity.title} {activity.intro} {activity.body}".lower()
                for word in self.NOT_THERE:
                    self.assertNotIn(word, text)
                self.assertEqual(len(page.context["script"]), 0)

    def test_seeding_again_unlinks_the_website_scenes(self):
        activity = Activity.objects.get(kind=Activity.Kind.MINECRAFT)
        activity.script = Activity.objects.get(slug="everyday-conversations")
        activity.save()
        call_command("seed_content", verbosity=0)
        activity.refresh_from_db()
        self.assertIsNone(activity.script)


class LearningPathwayTests(TestCase):
    """Topics grouped by learning area on the home page and the Learn page (four areas since 31 Dec 2026)."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)

    names_for_visitors = ["Practical Integration", "Social Integration", "Economic Integration", "Personal Empowerment"]

    def names(self, url="/en/learn/"):
        return [p["name"] for p in self.client.get(url).context["pathways"]]

    def test_empty_pathways_are_hidden(self):
        for url in ("/en/", "/en/learn/"):
            self.assertEqual(self.names(url), self.names_for_visitors)
        Track.objects.filter(category=Track.Category.SOCIAL).update(is_published=False)
        for url in ("/en/", "/en/learn/"):
            self.assertNotContains(self.client.get(url), "Social Integration")

    def test_pathway_appears_with_its_first_published_topic(self):
        Track.objects.filter(category=Track.Category.EMPOWERMENT).update(is_published=False)
        topic = Track.objects.create(title_en="My strengths", level=Level.objects.get(code="introductory"), slug="my-strengths",
                                     category=Track.Category.EMPOWERMENT, is_published=False)
        self.assertNotIn("Personal Empowerment", self.names())
        topic.is_published = True
        topic.save()
        self.assertEqual(self.names()[-1], "Personal Empowerment")

    def test_every_category_has_a_description(self):
        self.assertEqual(set(DESCRIPTIONS), set(Track.Category))

    def test_labels_match_what_a_visitor_can_open(self):
        """"Open to all" activities open without an account; "Members" ones ask her to join."""
        checked = 0
        for pathway in self.client.get("/en/learn/").context["pathways"]:
            for track in pathway["tracks"]:
                for activity in track.open_activities:
                    r = self.client.get(f"/en/activity/{activity.slug}/")
                    self.assertEqual(r.status_code, 200 if activity.is_open_to_visitors and not track.required_quiz else 302, activity.slug)
                    checked += 1
        self.assertEqual(checked, Activity.objects.filter(is_published=True).count())

    def test_unpublished_activity_is_not_listed(self):
        Activity.objects.filter(slug="stay-safe-online-quiz").update(is_published=False)
        self.assertNotContains(self.client.get("/en/learn/"), "Safe or not safe?")

    def test_pages_are_translated(self):
        self.assertContains(self.client.get("/hy/learn/"), "Ուսումնական ուղղություններ")
        self.assertContains(self.client.get("/ru/learn/"), "Направления обучения")

    def test_learners_home_has_the_same_areas_and_every_course_once(self):
        self.client.force_login(complete_registration(User.objects.create_user(
            email="lia@example.com", password="apricot-river-7", display_name="Lia", goals="work",
            application_status=User.Application.ACCEPTED)))
        r = self.client.get("/en/my-path/")
        self.assertEqual([a["name"] for a in r.context["areas"]], self.names_for_visitors)
        courses = [c["track"].pk for a in r.context["areas"] for c in a["courses"]]
        self.assertCountEqual(courses, Track.objects.filter(is_published=True).values_list("pk", flat=True))


class TownTests(TestCase):
    """The learner's Home as a street of five houses, and the page of each area: they show her progress and the locks."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.course = Track.objects.get(slug="life-in-armenia")
        cls.locked = Track.objects.filter(is_published=True, required_quiz__isnull=False).first()

    def setUp(self):
        self.user = complete_registration(User.objects.create_user(
            email="town@example.com", password="apricot-river-7", display_name="Ani",
            application_status=User.Application.ACCEPTED))
        self.client.force_login(self.user)

    def home(self):
        r = self.client.get("/en/my-path/")
        return r, {a["category"]: a for a in r.context["areas"]}

    def row(self, track):
        r = self.client.get(f"/en/my-path/{track.category}/")
        return r, next(c for c in r.context["area"]["courses"] if c["track"] == track)

    def finish(self, track, right=1):
        for activity in track.published_activities():
            record_completion(self.user, activity, score=right, total=1)

    @staticmethod
    def windows(drawing, kind):
        return sum(rect["kind"].startswith(kind) for rect in drawing["rects"]) // 2  # two rectangles each

    def test_five_houses_and_four_boxes_lead_to_the_areas_and_the_certificate(self):
        r, areas = self.home()
        self.assertEqual(list(areas), [str(c) for c in Track.Category])
        for category in areas:
            self.assertContains(r, f'href="/en/my-path/{category}/"', count=2)  # her house and her box
            self.assertEqual(self.client.get(f"/en/my-path/{category}/").status_code, 200)
        self.assertContains(r, 'data-stop="', count=5)
        self.assertContains(r, 'class="her"', count=1)
        self.assertEqual(self.client.get("/en/my-path/nowhere/").status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get("/en/my-path/social/").status_code, 302)

    def test_a_window_is_dim_then_bright_and_the_certificate_follows_its_own_rule(self):
        house = self.home()[1]["practical"]["house"]
        self.assertEqual((self.windows(house, "window lit"), self.windows(house, "window half")), (0, 0))
        record_completion(self.user, self.course.published_activities().first())
        house = self.home()[1]["practical"]["house"]
        self.assertEqual(self.windows(house, "window half new"), 1)
        self.assertEqual(self.windows(self.home()[1]["practical"]["house"], "window half new"), 0)  # plays once
        self.finish(self.course)
        r, areas = self.home()
        self.assertEqual(self.windows(areas["practical"]["house"], "window lit new"), 1)
        self.assertEqual((areas["practical"]["finished"], areas["practical"]["counts"], r.context["cert_done"]), (1, True, 1))
        self.assertEqual(self.windows(r.context["certificate_house"], "window lit"), 1)
        self.assertContains(self.row(self.course)[0], "Counts for your certificate")

    def test_a_course_is_not_finished_until_its_quiz_is_passed(self):
        self.finish(self.course, right=0)
        r, row = self.row(self.course)
        self.assertFalse(row["finished"])
        self.assertContains(r, "Pass the quiz to finish")
        self.assertContains(r, f'href="{row["to_pass"].get_absolute_url()}"')
        self.assertContains(r, "Finish one course here for your certificate")
        Activity.objects.exclude(track=self.course).update(is_published=False)
        r, _ = self.home()  # nothing else left: her Home leads to the quiz too
        self.assertContains(r, f'href="{row["to_pass"].get_absolute_url()}"')

    def test_the_area_page_starts_with_the_course_she_is_in(self):
        last = [t for t in Track.objects.filter(category="economic", is_published=True) if not t.required_quiz_id][-1]
        record_completion(self.user, last.published_activities().first())
        r, row = self.row(last)
        self.assertEqual(r.context["area"]["courses"][0]["track"], last)
        self.assertContains(r, f'href="{row["next"].get_absolute_url()}"')
        self.assertContains(r, "Opens when you pass the quiz")  # the locked one says what opens it
        self.assertContains(r, f'href="{self.locked.required_quiz.track.get_absolute_url()}"')

    def test_a_course_that_has_just_opened_is_announced_once_at_its_house(self):
        self.home()
        record_completion(self.user, self.locked.required_quiz, score=1, total=1)
        r, _ = self.home()
        self.assertEqual((r.context["lead"]["track"], r.context["here"]), (self.locked, self.locked.category))
        self.assertContains(r, "A new course is open for you", count=1)
        r, _ = self.home()
        self.assertNotContains(r, "A new course is open for you")
        self.assertEqual(r.context["lead"], r.context["resume"])

    def test_she_walks_back_from_the_area_she_visited(self):
        self.home()
        self.client.get("/en/my-path/empowerment/")
        self.assertContains(self.home()[0], 'data-from="empowerment"')

    def test_she_stands_at_the_certificate_when_everything_is_finished(self):
        for activity in Activity.objects.filter(is_published=True):
            record_completion(self.user, activity, score=1, total=1)
        r, _ = self.home()
        self.assertEqual((r.context["here"], r.context["cert_done"]), ("certificate", 4))
        self.assertContains(r, "Get my certificate")

    def test_an_area_without_courses_keeps_its_house(self):
        Track.objects.filter(category="social").update(is_published=False)
        r, areas = self.home()
        self.assertEqual(areas["social"]["total"], 0)
        self.assertContains(self.client.get("/en/my-path/social/"), "The first course is coming soon.")

    def test_any_number_of_courses_makes_a_house_with_its_windows_on_the_wall(self):
        for kind in SIGNS:
            for count in (*range(0, 14), 40):
                drawing = house(kind, [DONE] * count)
                self.assertEqual(self.windows(drawing, "window"), min(count, 12))
                panes = [r for r in drawing["rects"] if r["kind"].startswith("window")]
                self.assertTrue(all(r["x"] >= 2 and r["x"] + r["w"] <= 42 and r["y"] + r["h"] <= 55 for r in panes), count)
        self.assertEqual(set(SIGNS), {*Track.Category, CERTIFICATE})
        almost = house("economic", [DONE] * 39 + [DARK])
        self.assertEqual(self.windows(almost, "window lit"), 11)  # the last window waits for the last course

    def test_every_drawn_course_has_its_picture(self):
        for slug in (*DRAWN, "a-course-added-later"):
            self.assertIsNotNone(finders.find(course_picture(slug)), slug)
        for area in Track.Category:
            self.assertIsNotNone(finders.find(f"img/places/{area}.png"), area)

