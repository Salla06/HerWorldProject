"""End-to-end checks of the participant journey and the team tools.

Run with:  python manage.py test
"""
import io
import json
import os
import re
import subprocess
import sys
from datetime import timedelta
from unittest import mock

from django.conf import settings
from django.core import mail
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from accounts.models import InviteCode, User
from surveys.registration import registration_survey
from surveys.testing import complete_registration, questionnaire_data
from certificates.models import Certificate
from core.assets import ASSETS, page_version
from core.models import Feedback
from core.templatetags.herworld import rich
from learning.models import Activity, Attempt, Track
from learning.testing import finish_one_course_per_area


@override_settings(AXES_ENABLED=True)
class JourneyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)

    def register(self, email, **extra):
        """Fill in the sign-up form only (the account is not confirmed yet)."""
        data = {"display_name": "Anahit", "email": email, "password": "apricot-river-7", "password_confirm": "apricot-river-7",
                "preferred_language": "en", "goals": ["work"], "is_adult": "on", "consent": "on"}
        data.update(extra)
        return self.client.post("/en/join/", data)

    def join(self, email, answers=None, **extra):
        """Sign up, enter the emailed code and answer the questionnaire. Leaves her logged in."""
        self.register(email, **extra)
        code = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
        self.client.post("/en/join/confirm/", {"code": code})
        survey = registration_survey()
        return self.client.post(survey.get_absolute_url(), questionnaire_data(survey, **(answers or {})))

    def join_accepted(self, email, **extra):
        """Sign up, confirm the email, and have the team accept her into the pilot."""
        r = self.join(email, **extra)
        User.objects.filter(email=email).update(application_status=User.Application.ACCEPTED)
        return r

    def test_register_with_email_then_login(self):
        r = self.join("anahit@example.org")
        self.assertIn("/my-path/", r["Location"])
        user = User.objects.get(email="anahit@example.org")
        self.assertTrue(user.is_email_verified)
        self.assertIsNotNone(user.consent_at)
        self.client.post("/en/logout/")
        r = self.client.post("/en/login/", {"identifier": "Anahit@Example.org", "password": "apricot-river-7"})
        self.assertEqual(r.status_code, 302)
        self.assertIn("/my-path/", r["Location"])

    def test_sign_up_form_asks_for_email_not_phone(self):
        r = self.client.get("/en/join/")
        self.assertContains(r, 'type="email"')
        self.assertNotContains(r, "phone number")

    def test_register_requires_consent_and_rejects_duplicates(self):
        r = self.register("anahit@example.org", consent="")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.exists())
        self.join("anahit@example.org")
        self.client.post("/en/logout/")
        r = self.register("Anahit@Example.org")
        self.assertContains(r, "already exists")

    def test_invite_code_places_her_in_a_cohort(self):
        code = InviteCode.objects.get(cohort="Pilot 1")
        self.register("a@example.org", invite_code=code.code.lower())
        user = User.objects.get(email="a@example.org")
        self.assertFalse(user.is_email_verified)  # the code is still needed
        self.assertEqual(user.cohort, "Pilot 1")
        code.refresh_from_db()
        self.assertEqual(code.uses_left, 29)

    def test_wrong_passwords_lock_the_account(self):
        self.join("b@example.org")
        self.client.post("/en/logout/")
        for _ in range(6):
            r = self.client.post("/en/login/", {"identifier": "b@example.org", "password": "wrong-password"})
        self.assertContains(r, "Too many attempts", status_code=429)

    def test_quiz_scores_first_answer_and_saves_progress(self):
        self.join_accepted("c@example.org")
        quiz = Activity.objects.get(slug="interview-practice")
        questions = list(quiz.questions.all())
        url = quiz.get_absolute_url()
        self.client.get(url + "?q=1&restart=1")
        for n, question in enumerate(questions, start=1):
            wrong = question.choices.filter(is_correct=False).first()
            right = question.choices.filter(is_correct=True).first()
            if n == 1:  # first try wrong, then right: should not count
                self.client.post(f"{url}?q={n}", {"q": n, "choice": wrong.id})
            r = self.client.post(f"{url}?q={n}", {"q": n, "choice": right.id})
            self.assertContains(r, "feedback good")
        r = self.client.get(url + "?done=1")
        self.assertContains(r, "You answered all 3 questions correctly.")
        self.assertContains(r, "Your result is saved.")
        attempt = Attempt.objects.get(activity=quiz)
        self.assertEqual((attempt.score, attempt.total), (2, 3))
        self.assertIsNotNone(attempt.completed_at)

    def test_visitor_can_practise_a_quiz_without_saving(self):
        """Owner's decision, 20 Dec 2026: visitors try quizzes in practice mode; nothing is saved."""
        quiz = Activity.objects.get(slug="civic-basics-quiz")
        url = quiz.get_absolute_url()
        r = self.client.get(url + "?q=1&restart=1")
        self.assertContains(r, "Practice mode.")
        for n, question in enumerate(quiz.questions.all(), start=1):
            self.client.post(f"{url}?q={n}", {"choice": question.choices.get(is_correct=True).id})
        r = self.client.get(url + "?done=1")
        self.assertContains(r, "Practice complete. This result won")
        self.assertEqual(Attempt.objects.count(), 0)

    def test_visitor_reads_introductory_lessons_but_joins_for_minecraft(self):
        """Owner's brief, 30 Dec 2026: introductory topics are open without an account."""
        r = self.client.get(Activity.objects.get(slug="armenia-at-a-glance").get_absolute_url())
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "I finished this lesson")
        r = self.client.get(Activity.objects.get(kind=Activity.Kind.MINECRAFT).get_absolute_url())
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith("/en/join/?next="))

    def test_certificate_needs_completion(self):
        self.join_accepted("d@example.org")
        user = User.objects.get(email="d@example.org")
        r = self.client.post("/en/certificate/", {"name": "Anahit Petrosyan"})
        self.assertFalse(Certificate.objects.exists())  # activities not done yet
        finish_one_course_per_area(user)
        self.client.post("/en/certificate/", {"name": "Anahit Petrosyan"})
        cert = Certificate.objects.get(user=user)
        r = self.client.get(f"/en/certificate/pdf/{cert.code}/")
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF"))
        self.client.post("/en/logout/")
        r = self.client.get(f"/en/certificate/check/{cert.code}/")
        self.assertContains(r, "Valid certificate")
        self.assertContains(r, "Anahit completed")
        self.assertNotContains(r, "Petrosyan")  # public page shows the first name only
        r = self.client.get("/en/certificate/check/HW-FAKE0-FAKE0/")
        self.assertContains(r, "could not find")

    def test_download_and_delete_my_data(self):
        self.join("e@example.org")
        r = self.client.get("/en/account/my-data/")
        self.assertEqual(r.json()["account"]["email"], "e@example.org")
        r = self.client.post("/en/account/delete/", {"password": "apricot-river-7"})
        self.assertEqual(r.status_code, 302)
        self.assertFalse(User.objects.filter(email="e@example.org").exists())

    def test_survey_and_team_dashboard_and_export(self):
        self.join_accepted("f@example.org", answers={"conf_interview": "2"})
        self.client.post("/en/logout/")
        User.objects.create_superuser(email="admin@example.org", password="team-pass-123", display_name="Team")
        self.client.post("/en/login/", {"identifier": "admin@example.org", "password": "team-pass-123"})
        r = self.client.get("/team/dashboard/")
        self.assertContains(r, "Pilot dashboard")
        self.assertContains(r, "<td class=\"num\">2 <")  # baseline average of first question
        r = self.client.get("/team/export.csv")
        body = r.content.decode("utf-8-sig")
        self.assertIn("participant_id", body)
        self.assertNotIn("f@example.org", body)  # anonymous

    def test_pages_exist_in_three_languages(self):
        for lang, word in [("hy", "Միանալ"), ("ru", "Присоединиться"), ("en", "Join for free")]:
            r = self.client.get(f"/{lang}/")
            self.assertContains(r, word)
            self.assertContains(r, 'hreflang="ru"')

    def test_draft_guides_are_hidden_from_learners(self):
        self.join("g@example.org")
        r = self.client.get("/en/guides/replacing-your-passport/")
        self.assertEqual(r.status_code, 404)


class TeamAreaAndReportingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.admin = User.objects.create_superuser(email="admin@example.org", password="team-pass-123",
                                                  display_name="Team")

    def test_team_area_is_english_whatever_the_site_language(self):
        self.client.force_login(self.admin)
        self.client.cookies["django_language"] = "hy"
        r = self.client.get("/admin/learning/activity/")
        self.assertContains(r, "Select activity to change")
        r = self.client.get("/team/dashboard/")
        self.assertContains(r, "Pilot dashboard")

    def test_export_averages_only_scale_questions(self):
        from surveys.models import Survey, SurveyAnswer, SurveyResponse
        learner = User.objects.create_user(email="g@example.org", password="x-pass-1234", display_name="G")
        survey = Survey.objects.get(kind=Survey.Kind.BASELINE)
        self.assertTrue(survey.questions.filter(kind="yesno").exists())
        response = SurveyResponse.objects.create(survey=survey, user=learner)
        for q in survey.questions.all():
            SurveyAnswer.objects.create(response=response, question=q, value="4" if q.kind == "scale" else "no")
        self.client.force_login(self.admin)
        rows = self.client.get("/team/export.csv").content.decode("utf-8-sig").splitlines()
        header, row = rows[0].split(","), rows[-1].split(",")
        self.assertEqual(row[header.index("baseline_mean")], "4")

    def test_error_pages_are_shown_when_pages_load_with_htmx(self):
        r = self.client.get("/en/")
        self.assertContains(r, 'name="htmx-config"')
        self.assertContains(r, '"code":"...","swap":true')


class RichTextTests(TestCase):
    def test_heading_followed_by_text_in_same_block(self):
        from core.templatetags.herworld import rich
        html = rich("Intro.\n\n## Where to look\nThe site is gov.am.")
        self.assertIn("<h2>Where to look</h2>", html)
        self.assertIn("<p>The site is", html)
        self.assertNotIn("##", html)


class RedesignedPagesTests(TestCase):
    """The home page, My path and the lesson page render their new building blocks."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.user = complete_registration(User.objects.create_user(email="ani@example.com", password="apricot-river-7",
                                            display_name="Ani", goals="work"))

    def test_home_uses_official_logo_and_pathway_counts(self):
        r = self.client.get("/en/")
        self.assertContains(r, "herworld-logo-320.webp")
        n = Track.objects.filter(category="economic", is_published=True).count()
        self.assertContains(r, f"{n} topics")

    def test_path_offers_to_continue_where_left_off(self):
        first = Activity.objects.get(slug="armenia-at-a-glance")
        Attempt.objects.create(user=self.user, activity=first, completed_at="2026-12-18T10:00Z")
        self.client.force_login(self.user)
        r = self.client.get("/en/my-path/")
        self.assertEqual(r.context["resume"]["next"].slug, "civic-basics-quiz")
        self.assertContains(r, "Continue where you left off")

    def test_lesson_page_shows_topic_outline_and_position(self):
        self.client.force_login(self.user)
        r = self.client.get("/en/activity/civic-basics-quiz/")
        self.assertEqual((r.context["position"], r.context["count"]), (2, 2))
        self.assertContains(r, "Step 2 of 2")
        self.assertContains(r, 'aria-current="step"')


class MembersOnlyTests(TestCase):
    """Owner's decision, 18 Dec 2026: lessons, quizzes, guides, help near you and jobs need an account."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.user = complete_registration(User.objects.create_user(email="ani@example.com", password="apricot-river-7",
                                            display_name="Ani", goals="work"))

    # Topic pages, quizzes and scenes opened to visitors on 20 Dec 2026, introductory lessons on 30 Dec 2026.
    MEMBER_PAGES = ["/en/activity/minecraft-street/", "/en/guides/", "/en/my-path/"]

    def test_visitors_are_sent_to_sign_up_or_login(self):
        for url in self.MEMBER_PAGES:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertTrue(("/join/" in r["Location"]) or ("/login/" in r["Location"]), url)
            self.assertIn("next=", r["Location"], url)

    def test_public_pages_stay_open(self):
        for url in ["/en/", "/en/about/", "/en/learn/", "/en/join/", "/en/login/", "/en/privacy/",
                    "/en/learn/life-in-armenia/", "/en/activity/civic-basics-quiz/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_learners_can_open_member_pages(self):
        self.client.force_login(self.user)
        for url in self.MEMBER_PAGES:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def join_and_confirm(self, email, next_url):
        """Sign up from a members-only page, then enter the emailed code."""
        r = self.client.post("/en/join/", {
            "display_name": "Anahit", "email": email, "password": "apricot-river-7", "password_confirm": "apricot-river-7",
            "preferred_language": "en", "goals": ["work"], "is_adult": "on", "consent": "on",
            "next": next_url})
        self.assertIn("/join/confirm/", r["Location"])
        code = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
        r = self.client.post("/en/join/confirm/", {"code": code})
        survey = registration_survey()
        if not survey:
            return r
        form = self.client.get(r["Location"], follow=True)  # led to the questionnaire, which remembers the page
        return self.client.post(survey.get_absolute_url(),
                                {**questionnaire_data(survey), "next": form.context["next"]})

    def test_joining_returns_to_the_chosen_page(self):
        r = self.client.get("/en/join/?next=/en/guides/")
        self.assertContains(r, "This page is for members.")
        r = self.join_and_confirm("new@example.org", "/en/guides/")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], "/en/guides/")

    def test_join_ignores_an_off_site_next(self):
        r = self.join_and_confirm("evil@example.org", "https://evil.example.com/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/my-path/", r["Location"])

    def test_menus_for_visitors_and_learners(self):
        """Simplified 21 Dec 2026: visitors Welcome, Learn, Help, About; learners Home, Help, About."""
        def main_menu(response):
            html = response.content.decode()
            nav = html[html.index('<nav class="nav"'):html.index("</nav>", html.index('<nav class="nav"'))]
            return re.findall(r">([^<>]+)</a>", nav)
        self.assertEqual(main_menu(self.client.get("/en/")), ["Welcome", "Learn", "Help", "About"])
        self.client.force_login(self.user)
        r = self.client.get("/en/guides/")
        self.assertEqual(main_menu(r), ["Home", "Help", "About"])
        self.assertContains(r, 'href="/en/guides/" aria-current="page">Help')
        self.assertContains(r, "Log out")

    def test_topic_pages_mark_home_for_learners(self):
        self.client.force_login(self.user)
        r = self.client.get("/en/learn/life-in-armenia/")
        self.assertContains(r, 'href="/en/my-path/" aria-current="page">Home')

    def test_sitemap_lists_only_public_pages(self):
        body = self.client.get("/sitemap.xml").content.decode()
        self.assertIn("/en/about/", body)
        self.assertIn("/en/contact/", body)
        for gone_or_gated in ["/guides/", "/community/", "/vacancies/", "/team/", "/connect/", "/feedback/",
                              "/learn/civic-basics/"]:
            self.assertNotIn(gone_or_gated, body)


class BrandMentionTests(TestCase):
    """The public site may not use the mentorship programme's names or brands (owner, 25 Dec 2026).

    Every text a visitor or an email recipient can see comes from the templates, the Python code
    (emails, seeded content) or the translation files, so all of them are scanned, with the
    documentation. Text typed later in the admin is not covered.
    """

    # Written backwards: the repository is public, so the names should not be readable or found here either.
    FORBIDDEN = re.compile("|".join(word[::-1] for word in (
        "roid", "ocsenu", "egnahc rof maerd", "оксеню", "роид", "կսենւոյ", "րոիդ")), re.IGNORECASE)

    def test_no_programme_brand_in_anything_the_site_can_show(self):
        root = settings.BASE_DIR
        files = [f for pattern in ("templates/**/*.*", "locale/**/*.po", "static/**/*.js", "static/**/*.svg")
                 for f in root.glob(pattern)]
        files += [f for app in ("accounts", "certificates", "config", "core", "guides", "learning",
                                "mentoring", "surveys")
                  for f in (root / app).rglob("*.py") if f.name != "tests.py"]
        self.assertGreater(len(files), 50)
        files += [root / "README.md", *root.glob("docs/*.md"), *root.glob("team-guides/*.md")]
        found = [str(f.relative_to(root)) for f in files if self.FORBIDDEN.search(f.read_text(encoding="utf-8"))]
        self.assertEqual(found, [])


class HomePageTests(TestCase):
    """The welcome page for visitors (approved example, 25 Dec 2026)."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.user = complete_registration(User.objects.create_user(email="ani@example.com", password="apricot-river-7",
                                            display_name="Ani", goals="work"))

    def test_visitor_sees_join_offer_and_topics(self):
        r = self.client.get("/en/")
        self.assertContains(r, "Everything you get, <em>for free</em>", html=False)
        self.assertContains(r, "Life in Armenia: the basics")
        self.assertContains(r, 'href="/en/join/"')

    def test_survey_figures_are_on_about_and_not_on_the_welcome_page(self):  # owner's request, 30 Dec 2026
        for page, times in (("/en/", 0), ("/en/about/", 1)):
            r = self.client.get(page)
            self.assertContains(r, "<h2>What women told us</h2>", count=times)
            self.assertContains(r, "39<small>/49</small>", count=times)

    def test_cherry_tree_is_only_on_log_in_and_join(self):  # owner's correction, 31 Dec 2026
        for page, there in (("login/", True), ("join/", True), ("", False), ("about/", False), ("learn/", False)):
            html = self.client.get("/en/" + page).content.decode()
            self.assertEqual("img/tree/" in html, there, page)
            if not there:
                self.assertNotIn("data-petals", html)

    def test_hero_says_who_it_is_for_and_offers_two_ways_in(self):
        html = self.client.get("/en/").content.decode()
        hero = html[html.index('class="home-hero '):html.index('class="home-facts"')]
        self.assertIn("Discover new opportunities.", hero)
        self.assertIn("refugee, displaced and migrant women in Armenia", hero)
        self.assertIn('href="/en/learn/">Explore learning pathways', hero)
        self.assertIn('href="/en/about/">Discover HERworld', hero)
        self.assertNotIn("Any phone", html)  # removed at the owner's request

    def test_walk_has_a_text_and_a_picture_for_every_stop(self):
        """Without JavaScript or with reduced motion the walk is read as a page, so nothing may live in the script only."""
        for lang in ("en", "hy", "ru"):
            html = self.client.get(f"/{lang}/").content.decode()
            walk = html[html.index("data-day>"):html.index('class="home-facts"')]
            self.assertEqual(walk.count("<h1") + walk.count("<h2"), 6)
            self.assertEqual(len(re.findall(r"data-day-stop=", walk)), 6)
            for i in range(6):
                self.assertIn(f"img/walk/scene-{i}.png", walk)
            for name in re.findall(r"img/walk/[\w-]+\.png", walk):
                self.assertTrue((settings.BASE_DIR / "static" / name).exists(), name)

    def test_learn_page_has_a_picture_box_for_each_area_leading_to_its_topics(self):
        html = self.client.get("/en/learn/").content.decode()
        boxes = re.findall(r'class="place" href="#(\w+)"', html)
        self.assertEqual(boxes, ["practical", "social", "economic", "empowerment"])
        for area in boxes:
            self.assertIn(f'<section class="pathway" id="{area}"', html)
            self.assertIn(f"img/places/{area}.png", html)

    def test_home_is_translated(self):
        self.assertContains(self.client.get("/hy/"), "<em>Կերտե՛ք ձեր ապագան։</em>", html=False)
        self.assertContains(self.client.get("/ru/"), "<em>Создайте своё будущее.</em>", html=False)

    def test_learner_goes_to_her_own_home(self):
        self.client.force_login(self.user)
        r = self.client.get("/en/")
        self.assertRedirects(r, "/en/my-path/")


class WelcomeMenuTests(TestCase):
    """Visitors can get back to the welcome page from the menu, not only through the logo."""

    def test_visitor_menu_has_welcome_marked_current_on_home(self):
        r = self.client.get("/en/")
        self.assertContains(r, '>Welcome</a>')
        self.assertContains(r, 'href="/en/" aria-current="page">Welcome')
        r = self.client.get("/en/about/")
        self.assertContains(r, 'href="/en/" >Welcome')

    def test_welcome_label_is_translated(self):
        r = self.client.get("/hy/")
        self.assertContains(r, ">Գլխավոր</a>")

    def test_learners_see_home_not_welcome(self):
        user = User.objects.create_user(email="l@example.org", password="x-pass-1234", display_name="L")
        self.client.force_login(user)
        r = self.client.get("/en/about/")
        self.assertNotContains(r, ">Welcome</a>")
        self.assertContains(r, ">Home</a>")


class SimplerSiteTests(TestCase):
    """Fewer pages for learners (owner's decision, 21 Dec 2026).

    Quiz, team, connect, feedback, help-near-you and jobs pages were merged into others. The owner
    chose no redirects: the old addresses answer "Page not found", so nothing inside the site may
    still point to them.
    """

    REMOVED = ["/en/quizzes/", "/en/team/", "/en/connect/", "/en/feedback/", "/en/community/", "/en/vacancies/"]

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.user = complete_registration(User.objects.create_user(email="ani@example.com", password="apricot-river-7",
                                            display_name="Ani", goals="work"))

    def test_removed_pages_are_gone_without_redirects(self):
        for url in self.REMOVED:
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.client.force_login(self.user)
        for url in self.REMOVED:
            self.assertEqual(self.client.get(url).status_code, 404, url)

    def test_team_dashboard_is_untouched(self):
        # /team/ (no language prefix) is the team's area, not the old public team page.
        self.assertEqual(self.client.get("/team/dashboard/").status_code, 302)

    def crawl(self):
        """Follow every internal link from the home page; return {url: status} and who links where."""
        seen, todo, linked_from = {}, ["/en/"], {}
        skip = ("/logout/", "/i18n/", "/media/", "/static/", "/pdf/", "/my-data/", "/done/", "/register/", "/admin/")
        while todo:
            url = todo.pop()
            if url in seen:
                continue
            r = self.client.get(url, follow=True)
            seen[url] = r.status_code
            if "html" not in r.get("Content-Type", ""):
                continue
            for href in re.findall(r'href="(/[^"#?]*)', r.content.decode()):
                if href.startswith("/en/") and not any(x in href for x in skip):
                    linked_from.setdefault(href, url)
                    todo.append(href)
        return seen, linked_from

    def test_no_page_links_to_a_missing_page(self):
        for user in (None, self.user):
            if user:
                self.client.force_login(user)
            seen, linked_from = self.crawl()
            broken = {u: linked_from.get(u) for u, status in seen.items() if status == 404}
            self.assertEqual(broken, {}, f"broken links (page: linked from) for {user or 'visitor'}")
            self.assertGreater(len(seen), 10)

    def test_learn_page_is_for_visitors(self):
        self.assertContains(self.client.get("/en/learn/"), "Life in Armenia: the basics")
        self.client.force_login(self.user)
        self.assertRedirects(self.client.get("/en/learn/"), "/en/my-path/")

    def test_home_has_no_five_steps_block_but_keeps_topics(self):
        self.client.force_login(self.user)
        r = self.client.get("/en/my-path/")
        self.assertNotContains(r, "Your 5 steps")
        self.assertContains(r, "Life in Armenia: the basics")
        self.assertContains(r, "Get a consultation")
        self.assertContains(r, "Your certificate")

    def test_help_asks_one_question_and_every_answer_leads_to_a_part(self):
        from core.models import Resource, Vacancy
        Vacancy.objects.create(title="Shop assistant", employer="Kind Shop", url="https://example.org/job")
        self.client.force_login(self.user)
        r = self.client.get("/en/guides/")
        self.assertContains(r, "What do you need?")
        html = r.content.decode()
        answers = re.findall(r'href="#([\w-]+)" data-need="(\w+)"', html)
        self.assertIn(("need-jobs", "jobs"), answers)
        self.assertEqual(answers[-1], ("everything", "all"))
        parts = " ".join(re.findall(r'data-for="([^"]+)"', html)).split()
        for anchor, need in answers:
            self.assertEqual(html.count(f'id="{anchor}"'), 1, anchor)
            self.assertTrue(need == "all" or need in parts, need)
        self.assertContains(r, Resource.objects.filter(is_published=True).first().name)
        self.assertContains(r, "Shop assistant")
        self.assertContains(r, "staff.am")

    def test_help_page_stays_members_only(self):
        r = self.client.get("/en/guides/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/join/", r["Location"])

    def test_about_shows_the_team(self):
        from core.models import TeamMember
        TeamMember.objects.create(name="Madlen", role="Project lead")
        r = self.client.get("/en/about/")
        self.assertContains(r, "The people behind HERworld")
        self.assertContains(r, "Madlen")

    def test_team_bio_with_several_lines_is_a_list(self):
        from core.models import TeamMember
        TeamMember.objects.create(name="Ani", role="Mentor", bio="Finds partners\r\n\r\nChecks the lessons\n")
        TeamMember.objects.create(name="Nare", role="Designer", bio="Draws everything")
        r = self.client.get("/en/about/")
        self.assertContains(r, "<li>Finds partners</li><li>Checks the lessons</li>", html=True)
        self.assertContains(r, '<p class="does">Draws everything</p>', html=True)

    def test_team_photo_is_made_small_square_and_without_hidden_data(self):
        from io import BytesIO

        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image

        from core.models import TeamMember
        exif = Image.Exif()
        exif[0x010F] = "PhoneMaker"
        raw = BytesIO()
        Image.new("RGB", (1200, 1600), "pink").save(raw, "JPEG", exif=exif)
        member = TeamMember.objects.create(name="Ani", role="Mentor", photo=SimpleUploadedFile("ani.jpeg", raw.getvalue()))
        with member.photo.open() as f:
            image = Image.open(f)
            self.assertEqual((image.size, image.format, len(image.getexif())), ((800, 800), "JPEG", 0))
        stored = member.photo.name
        member.role = "Lead mentor"
        member.save()  # saving the text again must not store the photo a second time
        self.assertEqual(member.photo.name, stored)

    def test_contact_form_saves_a_message(self):
        r = self.client.post("/en/contact/", {"message": "The quiz is great", "rating": "5", "website": ""})
        self.assertRedirects(r, "/en/contact/")
        self.assertEqual(Feedback.objects.get().message, "The quiz is great")
        # The spam trap: a filled hidden field is thanked but not stored.
        self.client.post("/en/contact/", {"message": "spam", "website": "http://spam.example"})
        self.assertEqual(Feedback.objects.count(), 1)

    def test_new_labels_are_translated(self):
        self.assertContains(self.client.get("/hy/"), ">Օգնություն</a>")
        self.assertContains(self.client.get("/ru/"), ">Помощь</a>")
        self.assertContains(self.client.get("/hy/contact/"), "Կապ մեզ հետ")
        self.assertContains(self.client.get("/ru/contact/"), "Связаться с нами")


class ContactReplyTests(TestCase):
    """The contact form stores the message and answers once, automatically (core/contact.py)."""

    def send(self, lang="en", **data):
        return self.client.post(f"/{lang}/contact/", {
            "message": "How do I join?", "email": "ani@example.org", "token": "page-1", **data})

    def replies(self):
        return [m for m in mail.outbox if m.to != [settings.CONTACT_EMAIL]]

    def notices(self):
        return [m for m in mail.outbox if m.to == [settings.CONTACT_EMAIL]]

    def test_team_is_told_once_without_personal_data(self):
        self.send(name="Ani", message="My private story")
        self.send(name="Ani", message="My private story")
        self.send(email="", token="page-2")  # anonymous messages count too
        self.assertEqual(len(self.notices()), 2)
        email, feedback = self.notices()[0], Feedback.objects.get(name="Ani")
        for part in (email.subject, email.body, email.alternatives[0][0]):
            for private in ("My private story", "ani@example.org", "Ani"):
                self.assertNotIn(private, part)
        self.assertIn(f"{settings.SITE_URL}/admin/core/feedback/{feedback.pk}/change/", email.body)

    def test_team_notices_have_a_daily_limit(self):
        with mock.patch("core.contact.NOTICES_PER_DAY", 1):
            self.send()
            self.send(token="page-2")
        self.assertEqual(len(self.notices()), 1)
        self.assertEqual(Feedback.objects.count(), 2)

    def test_messages_are_deleted_after_12_months(self):
        from core.contact import delete_old_messages
        old, recent = (Feedback.objects.create(message=m) for m in ("old", "recent"))
        Feedback.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=366))
        Feedback.objects.filter(pk=recent.pk).update(created_at=timezone.now() - timedelta(days=364))
        self.assertEqual(delete_old_messages(), 1)
        self.assertEqual(Feedback.objects.get(), recent)
        Feedback.objects.update(created_at=timezone.now() - timedelta(days=366))
        self.send()  # a new message also clears the old ones
        self.assertEqual(Feedback.objects.get().message, "How do I join?")

    def test_one_message_gets_exactly_one_reply(self):
        r = self.client.post("/en/contact/", {"message": "How do I join?", "email": "ani@example.org",
                                              "token": "page-1"}, follow=True)
        self.assertContains(r, "A member of the team will reply to you by email.")
        self.send()  # the same form again: a double click
        feedback = Feedback.objects.get()
        self.assertEqual(feedback.email, "ani@example.org")
        self.assertIsNotNone(feedback.acknowledged_at)
        self.assertEqual(len(self.replies()), 1)
        email = self.replies()[0]
        self.assertEqual(email.to, ["ani@example.org"])
        self.assertEqual(email.subject, "We've received your message")
        self.assertEqual(email.reply_to, [settings.CONTACT_EMAIL])
        self.assertEqual(email.extra_headers["Auto-Submitted"], "auto-replied")
        for body in (email.body, email.alternatives[0][0]):
            self.assertIn("a member of our team will reply to you personally", body)
            self.assertIn("the email address you registered with", body)

    def test_a_changed_message_from_the_same_page_is_a_new_message(self):
        self.send()
        self.send(message="One more question")
        self.assertEqual(Feedback.objects.count(), 2)
        self.assertEqual(len(self.replies()), 2)

    def test_every_page_load_has_its_own_token(self):
        tokens = {self.client.get("/en/contact/").context["form"]["token"].value() for _ in range(2)}
        self.assertEqual(len(tokens), 2)

    def test_reply_uses_the_language_of_the_page(self):
        self.send("hy")
        self.send("ru", token="page-2")
        self.assertIn("Մենք ստացել ենք", self.replies()[0].subject)
        self.assertIn("лично ответит вам", self.replies()[1].body)

    def test_reply_never_repeats_what_was_typed(self):
        # Otherwise anyone could use the site to send their own text to someone else.
        self.send(name="BUY-NOW", message="http://spam.example")
        email = self.replies()[0]
        for part in (email.subject, email.body, email.alternatives[0][0]):
            self.assertNotIn("BUY-NOW", part)
            self.assertNotIn("spam.example", part)

    def test_without_an_address_the_message_is_kept_and_nothing_is_sent(self):
        self.send(email="")
        self.assertEqual(Feedback.objects.count(), 1)
        self.assertEqual(self.replies(), [])

    def test_wrong_address_is_refused_and_spam_gets_no_reply(self):
        r = self.send(email="ani@")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["form"].errors["email"])
        self.assertContains(r, "How do I join?")  # what she wrote is still there
        self.send(website="http://spam.example")
        self.assertEqual(Feedback.objects.count(), 0)
        self.assertEqual(self.replies(), [])

    def test_limits_stop_the_replies_but_never_the_messages(self):
        for n in range(5):
            self.send(token=f"page-{n}", email="Ani@example.org" if n % 2 else "ani@example.org")
        self.assertEqual(len(self.replies()), 3)
        with mock.patch("core.contact.REPLIES_PER_DAY", 3):
            self.send(token="other", email="lena@example.org")
        self.assertEqual(len(self.replies()), 3)
        self.assertEqual(Feedback.objects.count(), 6)

    def test_mail_failure_keeps_the_message_and_logs_no_address(self):
        with mock.patch("core.contact.send_designed", side_effect=OSError("ani@example.org refused")), \
                self.assertLogs("core.contact", "ERROR") as logs:
            self.assertEqual(self.send().status_code, 302)
        self.assertNotIn("ani@example.org", "".join(logs.output))
        self.assertIsNone(Feedback.objects.get().acknowledged_at)

    @override_settings(EMAIL_READY=False)
    def test_without_an_email_service_the_message_is_kept(self):
        self.send()
        self.assertIsNone(Feedback.objects.get().acknowledged_at)
        self.assertEqual(self.replies(), [])

    def test_the_team_sees_the_address_in_the_admin(self):
        self.send()
        self.client.force_login(User.objects.create_superuser("boss", password="x"))
        self.assertContains(self.client.get("/admin/core/feedback/"), "ani@example.org")


class InstagramAndHelpLogoTests(TestCase):
    """The Instagram link in the header and organisation logos on Help (owner's brief, 30 Dec 2026)."""

    def test_instagram_link_opens_safely_in_a_new_tab(self):
        r = self.client.get("/en/")
        self.assertContains(r, 'href="https://www.instagram.com/herworldproject/"')
        html = r.content.decode()
        tag = re.search(r'<a[^>]*instagram\.com[^>]*>', html).group(0)
        self.assertIn('target="_blank"', tag)
        self.assertIn("noopener", tag)
        self.assertContains(r, "HERworld on Instagram")

    def test_help_shows_a_logo_only_for_organisations_that_have_one(self):
        from core.models import Resource
        call_command("seed_content", verbosity=0)
        self.client.force_login(complete_registration(User.objects.create_user(
            email="h@example.org", password="x-pass-1234", display_name="H")))
        Resource.objects.all().update(is_published=True)
        Resource.objects.update(logo="")
        self.assertNotContains(self.client.get("/en/guides/"), "org-logo")
        first = Resource.objects.first()
        Resource.objects.filter(pk=first.pk).update(logo="logos/example.png")
        self.assertContains(self.client.get("/en/guides/"), 'src="/media/logos/example.png"', count=1)

    def test_about_hides_the_team_until_there_is_a_profile(self):
        self.assertNotContains(self.client.get("/en/about/"), "The people behind HERworld")


class FooterAndLogoutMessageTests(TestCase):
    """Owner's requests of 31 Dec 2026: Instagram's logo in the footer, a logout message that leaves."""

    def test_footer_shows_the_logo_and_keeps_the_name_for_screen_readers(self):
        for lang in ("hy", "ru", "en"):
            html = self.client.get(f"/{lang}/").content.decode()
            link = re.search(r'<a class="insta-handle".*?</a>', html, re.S).group(0)
            self.assertIn("<svg", link)
            self.assertIn('<span class="visually-hidden">Instagram</span> @herworldproject', link)

    def test_only_the_logout_message_is_brief(self):
        self.client.force_login(User.objects.create_user(username="ani", password="a-long-Password-1"))
        r = self.client.post("/en/logout/", follow=True)
        self.assertContains(r, '<li class="brief info">You are logged out. See you soon!</li>', html=True)
        r = self.client.post("/en/contact/", {"message": "Hello"}, follow=True)
        self.assertNotContains(r, "brief")


class TeamContentTests(TestCase):
    """Organisations and courses supplied by the team on 30 Dec 2026 (core/content/)."""

    def seed(self):
        call_command("seed_content", verbosity=0, stdout=io.StringIO())

    def member(self):
        return complete_registration(User.objects.create_user(
            email="h@example.org", password="x-pass-1234", display_name="H"))

    def test_every_organisation_and_course_text_exists_in_three_languages(self):
        from core.content.help_organisations import ORGANISATIONS
        for o in ORGANISATIONS:
            for field in ("name", "description"):
                self.assertTrue(all(o[field].values()), o["name"]["en"])
        for t in json.loads((settings.BASE_DIR / "core/content/courses.json").read_text(encoding="utf-8")):
            texts = [t["title"], t["summary"]]
            for a in t["activities"]:
                texts += [a["title"]] + ([a["body"]] if "body" in a else [])
                for q in a.get("questions", []):
                    texts += [q["prompt"], q["explanation"], *q["choices"]]
            for text in texts:
                self.assertEqual({k for k, v in text.items() if v.strip()}, {"en", "ru", "hy"}, t["slug"])

    def test_loading_twice_keeps_what_the_team_changed(self):
        from core.models import Resource
        self.seed()
        resources, tracks = Resource.objects.count(), Track.objects.count()
        Track.objects.filter(slug="write-your-cv").update(title_en="My CV course")
        Resource.objects.filter(name_en="Mission Armenia").update(description_en="Edited by the team")
        self.seed()
        self.assertEqual((Resource.objects.count(), Track.objects.count()), (resources, tracks))
        self.assertTrue(Track.objects.filter(slug="write-your-cv", title_en="My CV course").exists())
        self.assertTrue(Resource.objects.filter(description_en="Edited by the team").exists())

    def test_entries_of_the_first_version_are_replaced_not_duplicated(self):
        from core.models import Resource
        old = Resource.objects.create(name_en="UNHCR HELP Armenia", category="support",
                                      url="https://help.unhcr.org/armenia/", description_en="Old")
        self.seed()
        old.refresh_from_db()
        self.assertEqual(old.name_en, "UNHCR Armenia: Help")
        self.assertTrue(old.logo)

    def test_help_shows_emergency_numbers_and_sections_in_the_guides_order(self):
        self.seed()
        self.client.force_login(self.member())
        r = self.client.get("/en/guides/")
        for tel in ("112", "103", "+37499887808"):
            self.assertContains(r, f'href="tel:{tel}"')
        html = r.content.decode()
        self.assertLess(html.index("Safety and protection</h2>"), html.index("Jobs and training</h2>"))
        self.assertEqual(html.count('id="need-jobs"'), 1)

    def test_the_cv_course_is_open_and_the_final_waits_for_week_five(self):
        self.seed()
        self.assertContains(self.client.get("/en/activity/academy-week-3/"), "Sample CV")
        final = Track.objects.get(slug="academy-final")
        self.assertEqual(final.required_quiz.slug, "academy-week-5-quiz")
        self.assertEqual(self.client.get("/en/activity/academy-week-6/").status_code, 302)


class RichTextTests(SimpleTestCase):
    def test_links_quotes_and_hidden_answers(self):
        self.assertIn('<a href="https://a.example/?x=1&amp;y=2" target="_blank" rel="noopener nofollow">here</a>',
                      rich("Look [here](https://a.example/?x=1&y=2)."))
        self.assertIn("<blockquote><p>One<br>Two</p></blockquote>", rich("> One\n> Two"))
        self.assertIn("<details><summary>Answer</summary>", rich("! Answer\n> Yes"))

    def test_armenian_sentence_is_large_with_its_translation_below(self):
        self.assertEqual(rich("> «Բարև ձեզ»։ • “Hello.”"),
                         '<figure class="say"><blockquote lang="hy"><p>«Բարև ձեզ»։</p></blockquote>'
                         "<figcaption>“Hello.”</figcaption></figure>")
        self.assertNotIn("<figcaption", rich("> «Բարև ձեզ»։"))
        self.assertEqual(rich("> «Hello»"), "<blockquote><p>«Hello»</p></blockquote>")

    def test_numbered_lines_become_steps(self):
        for text in ("1. Write\n2. Send", "- 1. Write\n- 2. Send"):
            self.assertEqual(rich(text), '<ol class="walk" data-steps><li>Write</li><li>Send</li></ol>')
        self.assertIn('start="3" style="--from:2"', rich("3. Third\n4. Fourth"))
        self.assertIn('<span class="say-line" lang="hy">Ե՞րբ</span> <span class="tr">When?</span>', rich("- 1. Ե՞րբ (When?)"))
        self.assertNotIn("walk", rich("2026 was a good year.\n1. Not a list"))

    def test_nothing_typed_becomes_html_or_a_script_link(self):
        out = rich('[x](javascript:alert(1)) <b>\n\n> <script>\n\n[a"b](https://e.example/"onclick=x)')
        for bad in ("<script", "<b>", 'href="javascript', '" onclick', '"onclick'):
            self.assertNotIn(bad, out)


class PrepareSiteTests(TestCase):
    """What the container does at each start, so the owner has no command to type (30 Dec 2026)."""

    def start(self, **env):
        out = io.StringIO()
        with mock.patch.dict("os.environ", env):
            call_command("prepare_site", stdout=out)
        return out.getvalue()

    def test_first_start_loads_the_content_and_creates_a_working_admin(self):
        log = self.start(ADMIN_USERNAME="admin", ADMIN_PASSWORD="Gen+erated/By=Render")
        self.assertTrue(Track.objects.filter(slug="write-your-cv").exists())
        self.assertNotIn("Gen+erated/By=Render", log)
        r = self.client.post("/admin/login/?next=/admin/", {"username": "admin", "password": "Gen+erated/By=Render"})
        self.assertRedirects(r, "/admin/")

    def test_later_starts_change_nothing_and_put_logos_back(self):
        from django.core.files.storage import default_storage
        self.start(ADMIN_PASSWORD="first-pass-1")
        admin = User.objects.get(is_superuser=True)
        admin.set_password("changed-by-owner-2")
        admin.save()
        Track.objects.filter(slug="write-your-cv").delete()
        Track.objects.filter(slug="digital-confidence").update(title_en="Edited")
        default_storage.delete("logos/unhcr.png")
        self.start(ADMIN_PASSWORD="first-pass-1")
        self.assertTrue(User.objects.get(is_superuser=True).check_password("changed-by-owner-2"))
        self.assertFalse(Track.objects.filter(slug="write-your-cv").exists())
        self.assertTrue(Track.objects.filter(title_en="Edited").exists())
        self.assertTrue(default_storage.exists("logos/unhcr.png"))

    def test_no_password_no_account(self):
        with mock.patch.dict("os.environ"):
            os.environ.pop("ADMIN_PASSWORD", None)
            call_command("prepare_site", stdout=io.StringIO())
        self.assertFalse(User.objects.filter(is_superuser=True).exists())


class WebAddressSettingsTests(SimpleTestCase):
    """With a bought web address, the owner types one setting in Render: SITE_URL."""

    def settings_for(self, site_url):
        env = {**os.environ, "DJANGO_DEBUG": "false", "DJANGO_SECRET_KEY": "test-only", "SITE_URL": site_url,
               "RENDER_EXTERNAL_HOSTNAME": "herworld-x.onrender.com"}
        for name in ("DJANGO_ALLOWED_HOSTS", "DJANGO_CSRF_TRUSTED_ORIGINS"):
            env.pop(name, None)
        code = ("import json; from config import settings as s; "
                "print(json.dumps([s.SITE_URL, s.ALLOWED_HOSTS, s.CSRF_TRUSTED_ORIGINS]))")
        out = subprocess.run([sys.executable, "-c", code], cwd=settings.BASE_DIR, env=env,
                             capture_output=True, text=True, check=True)
        return json.loads(out.stdout)

    def test_one_setting_is_enough_however_it_is_typed(self):
        for typed in ("https://example.org", "example.org", " https://example.org/en/ "):
            url, hosts, origins = self.settings_for(typed)
            self.assertEqual(url, "https://example.org")
            self.assertEqual(hosts, ["herworld-x.onrender.com", "example.org"])
            self.assertEqual(origins, ["https://herworld-x.onrender.com", "https://example.org"])

    def test_without_it_the_free_address_is_used(self):
        url, hosts, _ = self.settings_for("")
        self.assertEqual((url, hosts), ("https://herworld-x.onrender.com", ["herworld-x.onrender.com"]))


class OpenTabAfterUpdateTests(TestCase):
    """htmx keeps the <head>: a tab opened before an update must load its next page whole."""

    BOOSTED = {"HX-Request": "true", "HX-Boosted": "true"}

    def test_outdated_tab_loads_the_page_whole(self):
        for version in ({}, {"X-Page-Version": "old"}):
            r = self.client.get("/en/about/?a=1", headers={**self.BOOSTED, **version})
            self.assertEqual((r.status_code, r["HX-Redirect"]), (204, "/en/about/?a=1"))

    def test_current_tab_and_other_requests_are_left_alone(self):
        current = {**self.BOOSTED, "X-Page-Version": page_version()}
        for headers in (current, {}, {"HX-Request": "true"}):
            r = self.client.get("/en/about/", headers=headers)
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("HX-Redirect", r)
        self.assertContains(r, page_version())

    def test_a_form_is_handled_once_then_the_page_loads_whole(self):
        User.objects.create_user(email="ani@example.com", password="apricot-river-7", display_name="Ani",
                                 email_verified_at=timezone.now())
        r = self.client.post("/en/login/", {"identifier": "ani@example.com", "password": "apricot-river-7"},
                             headers=self.BOOSTED)
        self.assertEqual(r.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertEqual(self.client.get(r["Location"], headers=self.BOOSTED)["HX-Redirect"], r["Location"])

    def test_never_leaves_the_site(self):
        r = self.client.get("//evil.example/", headers=self.BOOSTED)
        self.assertFalse(r["HX-Redirect"].startswith("//"))

    def test_every_file_of_the_head_is_counted(self):
        head = (settings.BASE_DIR / "templates/base.html").read_text().split("</head>")[0]
        self.assertEqual(set(re.findall(r"static '((?:css|js)/[^']+)'", head)), set(ASSETS))
