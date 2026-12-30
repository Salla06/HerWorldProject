"""Security tests for accounts: admin privilege boundaries, login lockout, email confirmation."""
import re
from datetime import timedelta

from django.contrib.auth.models import Group
from django.contrib.staticfiles import finders
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import EmailVerification, User
from accounts.notifications import send_application_result
from surveys.registration import registration_survey
from surveys.testing import complete_registration, questionnaire_data


class FacilitatorAdminBoundaryTests(TestCase):
    """A facilitator can manage participants but never grant themselves (or anyone) more access."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)  # creates the "Facilitators" group
        cls.facilitator = User.objects.create_user(
            email="fac@example.org", password="team-pass-123", display_name="Fac",
            role=User.Role.FACILITATOR, is_staff=True)
        cls.facilitator.groups.add(Group.objects.get(name="Facilitators"))
        cls.superuser = User.objects.create_superuser(
            email="boss@example.org", password="team-pass-123", display_name="Boss")
        cls.learner = User.objects.create_user(email="learner@example.org", password="x-pass-1234",
                                               display_name="Learner")

    def setUp(self):
        self.client.force_login(self.facilitator)

    def change_url(self, user):
        return f"/admin/accounts/user/{user.pk}/change/"

    def form_data(self, user, **extra):
        data = {"display_name": user.display_name, "email": user.email or "", "phone": user.phone or "",
                "preferred_language": user.preferred_language, "goals": user.goal_list, "role": user.role,
                "cohort": user.cohort, "is_active": "on", "username": user.username}
        data.update(extra)
        return data

    def test_cannot_make_self_superuser_or_change_groups(self):
        page = self.client.get(self.change_url(self.facilitator)).content.decode()
        self.assertNotIn('name="is_superuser"', page)
        self.assertNotIn('name="user_permissions"', page)
        self.client.post(self.change_url(self.facilitator), self.form_data(
            self.facilitator, is_superuser="on", is_staff="on", groups=[], role="admin"))
        self.facilitator.refresh_from_db()
        self.assertFalse(self.facilitator.is_superuser)
        self.assertEqual(self.facilitator.role, User.Role.FACILITATOR)
        self.assertTrue(self.facilitator.groups.filter(name="Facilitators").exists())

    def test_cannot_edit_or_reset_password_of_a_superuser(self):
        r = self.client.post(self.change_url(self.superuser), self.form_data(self.superuser, display_name="Hacked"))
        self.assertEqual(r.status_code, 403)
        r = self.client.post(f"/admin/accounts/user/{self.superuser.pk}/password/",
                             {"password1": "new-pass-999!", "password2": "new-pass-999!"})
        self.assertEqual(r.status_code, 403)
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.check_password("team-pass-123"))

    def test_can_still_manage_learners_but_only_learner_or_mentor_roles(self):
        r = self.client.post(self.change_url(self.learner), self.form_data(self.learner, role="mentor"))
        self.assertEqual(r.status_code, 302)
        self.learner.refresh_from_db()
        self.assertEqual(self.learner.role, User.Role.MENTOR)
        r = self.client.post(self.change_url(self.learner), self.form_data(self.learner, role="facilitator"))
        self.assertEqual(r.status_code, 200)  # form error: not an allowed choice
        self.learner.refresh_from_db()
        self.assertEqual(self.learner.role, User.Role.MENTOR)
        self.assertFalse(self.learner.is_staff)

    def test_superuser_keeps_full_control(self):
        self.client.force_login(self.superuser)
        page = self.client.get(self.change_url(self.facilitator)).content.decode()
        self.assertIn('name="is_superuser"', page)


@override_settings(AXES_ENABLED=True)
class LoginLockoutTests(TestCase):
    """Six wrong passwords lock that account from that address, and nothing else."""

    @classmethod
    def setUpTestData(cls):
        now = timezone.now()
        User.objects.create_user(email="ani@example.org", password="apricot-river-7", display_name="Ani",
                                 email_verified_at=now)
        User.objects.create_user(email="mariam@example.org", password="apricot-river-7",
                                 display_name="Mariam", email_verified_at=now)

    def login(self, identifier, password, ip="203.0.113.5", forwarded=None):
        extra = {"REMOTE_ADDR": ip}
        if forwarded:
            extra["HTTP_X_FORWARDED_FOR"] = forwarded
        return self.client.post("/en/login/", {"identifier": identifier, "password": password}, **extra)

    def fail_six_times(self, identifier, **kw):
        for _ in range(6):
            r = self.login(identifier, "wrong-password", **kw)
        return r

    def test_lockout_does_not_spread_to_other_accounts_on_the_same_network(self):
        r = self.fail_six_times("ani@example.org")
        self.assertEqual(r.status_code, 429)
        r = self.login("mariam@example.org", "apricot-river-7")  # same IP, other person
        self.assertEqual(r.status_code, 302)

    def test_email_typed_in_capitals_counts_as_the_same_account(self):
        for typed in ["ani@example.org", "Ani@example.org", "ANI@EXAMPLE.ORG",
                      "ani@Example.org", " ani@example.org", "Ani@Example.Org"]:
            r = self.login(typed, "wrong-password")
        self.assertEqual(r.status_code, 429)

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_behind_the_proxy_the_real_visitor_address_is_used(self):
        proxy = "10.0.0.1"  # every request reaches the app from Render's proxy
        r = self.fail_six_times("ani@example.org", ip=proxy, forwarded="198.51.100.7")
        self.assertEqual(r.status_code, 429)
        # The owner, from her own phone, is not locked out by someone else's attempts.
        r = self.login("ani@example.org", "apricot-river-7", ip=proxy, forwarded="198.51.100.99")
        self.assertEqual(r.status_code, 302)

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_forged_forwarded_addresses_are_ignored(self):
        proxy = "10.0.0.1"
        for n in range(6):  # attacker puts a different fake address first each time
            r = self.login("ani@example.org", "wrong-password", ip=proxy,
                           forwarded=f"1.2.3.{n}, 198.51.100.7")
        self.assertEqual(r.status_code, 429)


class EmailVerificationTests(TestCase):
    """Sign-up is confirmed with a 6-digit emailed code; no admin approval (decision 2026-12-18)."""

    PASSWORD = "apricot-river-7"

    def sign_up(self, email="nare@example.org", lang="en"):
        return self.client.post(f"/{lang}/join/", {
            "display_name": "Nare", "email": email, "password": self.PASSWORD, "password_confirm": self.PASSWORD,
            "preferred_language": lang, "goals": ["work"], "is_adult": "on", "consent": "on"})

    def last_code(self):
        return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)

    def wrong(self, code):
        return f"{(int(code) + 1) % 10**6:06d}"

    def test_sign_up_sends_a_code_and_does_not_log_in(self):
        r = self.sign_up()
        self.assertRedirects(r, "/en/join/confirm/")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["nare@example.org"])
        self.assertIn(self.last_code(), mail.outbox[0].subject)
        user = User.objects.get(email="nare@example.org")
        self.assertFalse(user.is_email_verified)
        # Only a hash is stored, never the code itself.
        self.assertNotIn(self.last_code(), user.email_verification.code_hash)
        r = self.client.get("/en/my-path/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r["Location"])

    def test_right_code_confirms_and_logs_in(self):
        self.sign_up()
        r = self.client.post("/en/join/confirm/", {"code": self.last_code()})
        self.assertRedirects(r, "/en/my-path/", fetch_redirect_response=False)
        user = User.objects.get(email="nare@example.org")
        self.assertTrue(user.is_email_verified)
        self.assertFalse(EmailVerification.objects.filter(user=user).exists())
        self.assertEqual(self.client.get("/en/my-path/").status_code, 200)

    def test_code_with_spaces_is_accepted(self):
        self.sign_up()
        code = self.last_code()
        r = self.client.post("/en/join/confirm/", {"code": f"{code[:3]} {code[3:]}"})
        self.assertEqual(r.status_code, 302)

    def test_wrong_code_is_refused_and_blocked_after_five_tries(self):
        self.sign_up()
        code = self.last_code()
        for _ in range(EmailVerification.MAX_ATTEMPTS):
            r = self.client.post("/en/join/confirm/", {"code": self.wrong(code)})
            self.assertEqual(r.status_code, 200)
        self.assertContains(r, "too many tries")
        r = self.client.post("/en/join/confirm/", {"code": code})  # even the right one now
        self.assertContains(r, "no longer works")
        self.assertFalse(User.objects.get(email="nare@example.org").is_email_verified)

    def test_code_expires(self):
        self.sign_up()
        code = self.last_code()
        EmailVerification.objects.update(sent_at=timezone.now() - timedelta(hours=25))
        r = self.client.post("/en/join/confirm/", {"code": code})
        self.assertContains(r, "no longer works")

    def test_new_code_needs_a_minute_and_replaces_the_old_one(self):
        self.sign_up()
        old = self.last_code()
        r = self.client.post("/en/join/confirm/new-code/", follow=True)
        self.assertContains(r, "wait a minute")
        self.assertEqual(len(mail.outbox), 1)
        EmailVerification.objects.update(sent_at=timezone.now() - timedelta(minutes=2))
        self.client.post("/en/join/confirm/new-code/")
        self.assertEqual(len(mail.outbox), 2)
        new = self.last_code()
        if new != old:  # 1 in a million they are equal
            r = self.client.post("/en/join/confirm/", {"code": old})
            self.assertContains(r, "not right")
        r = self.client.post("/en/join/confirm/", {"code": new})
        self.assertEqual(r.status_code, 302)

    def test_code_page_needs_email_and_password_first(self):
        r = self.client.get("/en/join/confirm/")
        self.assertIn("/login/", r["Location"])
        r = self.client.post("/en/join/confirm/new-code/")
        self.assertIn("/login/", r["Location"])
        self.assertEqual(len(mail.outbox), 0)

    def test_login_before_confirming_goes_to_the_code_page(self):
        self.sign_up()
        self.client.logout()  # e.g. she comes back later on another phone
        EmailVerification.objects.update(sent_at=timezone.now() - timedelta(minutes=2))
        r = self.client.post("/en/login/", {"identifier": "nare@example.org", "password": self.PASSWORD})
        self.assertRedirects(r, "/en/join/confirm/", fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)  # not logged in
        self.assertEqual(len(mail.outbox), 2)  # a fresh code, since the first may be lost
        r = self.client.post("/en/join/confirm/", {"code": self.last_code()})
        self.assertEqual(r.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)

    def test_login_right_after_sign_up_does_not_send_a_second_email(self):
        self.sign_up()
        self.client.logout()
        self.client.post("/en/login/", {"identifier": "nare@example.org", "password": self.PASSWORD})
        self.assertEqual(len(mail.outbox), 1)

    def test_wrong_password_never_reaches_the_code_page(self):
        self.sign_up()
        self.client.logout()
        r = self.client.post("/en/login/", {"identifier": "nare@example.org", "password": "wrong-pass-1"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get("/en/join/confirm/").status_code, 302)

    def test_email_is_written_in_her_language(self):
        self.sign_up(lang="ru")
        self.assertIn("HERworld", mail.outbox[0].subject)
        self.assertRegex(mail.outbox[0].body, "[а-яА-Я]")

    def test_password_reset_also_confirms_the_email(self):
        user = User.objects.create_user(email="taken@example.org", password="someone-else-1",
                                        display_name="X")
        self.client.post("/en/password-reset/", {"email": "taken@example.org"})
        link = re.search(r"(/en/password-reset/[^/\s]+/[^/\s]+/)", mail.outbox[-1].body).group(1)
        r = self.client.get(link, follow=True)
        self.client.post(r.redirect_chain[-1][0], {"new_password1": "my-own-pass-42",
                                                   "new_password2": "my-own-pass-42"})
        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)
        r = self.client.post("/en/login/", {"identifier": "taken@example.org", "password": "my-own-pass-42"})
        self.assertIn("/my-path/", r["Location"])

    def test_superuser_and_team_created_accounts_need_no_code(self):
        boss = User.objects.create_superuser(email="boss@example.org", password="team-pass-123",
                                             display_name="Boss")
        self.assertTrue(boss.is_email_verified)
        self.client.force_login(boss)
        self.client.post("/admin/accounts/user/add/", {
            "display_name": "Lilit", "email": "lilit@example.org", "role": "learner",
            "password1": "lilit-pass-123", "password2": "lilit-pass-123", "usable_password": "true"})
        self.assertTrue(User.objects.get(email="lilit@example.org").is_email_verified)

    def test_team_can_mark_an_email_confirmed(self):
        boss = User.objects.create_superuser(email="boss@example.org", password="team-pass-123",
                                             display_name="Boss")
        self.sign_up()
        nare = User.objects.get(email="nare@example.org")
        self.client.force_login(boss)
        self.client.post("/admin/accounts/user/", {"action": "mark_email_confirmed",
                                                   "_selected_action": [nare.pk]})
        nare.refresh_from_db()
        self.assertTrue(nare.is_email_verified)
        self.assertFalse(EmailVerification.objects.filter(user=nare).exists())


class PilotApplicationTests(TestCase):
    """Signing up is an application to the pilot; the team accepts or waitlists it in the admin."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)
        cls.facilitator = User.objects.create_user(
            email="fac@example.org", password="team-pass-123", display_name="Fac",
            role=User.Role.FACILITATOR, is_staff=True)
        cls.facilitator.groups.add(Group.objects.get(name="Facilitators"))

    def make_applicant(self, email="ani@example.org", lang="en", verified=True, **extra):
        return complete_registration(User.objects.create_user(
            email=email, password="apricot-river-7", display_name="Ani", preferred_language=lang,
            email_verified_at=timezone.now() if verified else None, **extra))

    def act(self, action, *users):
        self.client.force_login(self.facilitator)
        return self.client.post("/admin/accounts/pilotapplication/", {
            "action": action, "_selected_action": [u.pk for u in users]})

    def test_new_sign_up_is_pending_and_page_says_it_is_an_application(self):
        r = self.client.get("/en/join/")
        self.assertContains(r, "HERworld is in its pilot phase")
        self.assertContains(r, "Send my application")
        self.client.post("/en/join/", {
            "display_name": "Ani", "email": "new@example.org", "password": "apricot-river-7", "password_confirm": "apricot-river-7",
            "preferred_language": "en", "goals": ["citizenship"], "is_adult": "on", "consent": "on"})
        code = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
        r = self.client.post("/en/join/confirm/", {"code": code}, follow=True)
        self.assertContains(r, "Last step of your registration")
        r = self.client.post(r.request["PATH_INFO"], questionnaire_data(registration_survey()), follow=True)
        user = User.objects.get(email="new@example.org")
        self.assertEqual(user.application_status, User.Application.PENDING)
        self.assertFalse(user.is_participant)
        self.assertContains(r, "Your application is with the team")

    def test_old_goal_values_are_no_longer_offered(self):
        r = self.client.get("/en/join/")
        self.assertContains(r, 'value="citizenship"')
        self.assertNotContains(r, 'value="business"')

    def test_list_shows_confirmed_learners_waiting_by_default(self):
        waiting = self.make_applicant("w@example.org")
        self.make_applicant("u@example.org", verified=False)
        self.make_applicant("a@example.org", application_status=User.Application.ACCEPTED)
        self.make_applicant("mentor@example.org", role=User.Role.MENTOR)
        self.client.force_login(self.facilitator)
        r = self.client.get("/admin/accounts/pilotapplication/")
        self.assertContains(r, "w@example.org")
        self.assertNotContains(r, "u@example.org")  # email not confirmed: not an application yet
        self.assertNotContains(r, "a@example.org")  # already decided
        self.assertNotContains(r, "mentor@example.org")  # only learners apply
        r = self.client.get("/admin/accounts/pilotapplication/?decision=all")
        self.assertContains(r, "a@example.org")
        self.assertEqual(waiting.application_status, User.Application.PENDING)

    def test_accept_records_who_and_when_and_emails_her_in_her_language(self):
        ani = self.make_applicant(lang="hy")
        mail.outbox.clear()
        self.act("accept", ani)
        ani.refresh_from_db()
        self.assertEqual(ani.application_status, User.Application.ACCEPTED)
        self.assertEqual(ani.application_decided_by, self.facilitator)
        self.assertIsNotNone(ani.application_decided_at)
        self.assertTrue(ani.is_participant)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["ani@example.org"])
        self.assertIn("փորձնական", mail.outbox[0].subject)  # Armenian subject
        self.assertIn("/login/", mail.outbox[0].body)

    def test_waitlist_emails_her_and_keeps_progress_unsaved(self):
        ani = self.make_applicant()
        mail.outbox.clear()
        self.act("waitlist", ani)
        ani.refresh_from_db()
        self.assertEqual(ani.application_status, User.Application.WAITLISTED)
        self.assertIn("waiting list", mail.outbox[0].subject)
        self.assertIn("open to every woman", mail.outbox[0].body)
        self.client.force_login(ani)
        r = self.client.get("/en/my-path/")
        self.assertContains(r, "You are on the waiting list")

    def test_a_failed_email_keeps_the_decision_and_warns_the_team(self):
        ani = self.make_applicant()
        with self.settings(EMAIL_BACKEND="accounts.tests.BrokenEmailBackend"):
            r = self.act("accept", ani)
        ani.refresh_from_db()
        self.assertEqual(ani.application_status, User.Application.ACCEPTED)
        self.assertContains(self.client.get(r["Location"]), "could not be sent")

    def test_status_cannot_be_edited_by_hand_in_participants(self):
        ani = self.make_applicant()
        self.client.force_login(self.facilitator)
        page = self.client.get(f"/admin/accounts/user/{ani.pk}/change/").content.decode()
        self.assertNotIn('name="application_status"', page)

    def test_only_accepted_participants_have_progress_saved(self):
        from learning.models import Activity, Attempt
        from learning.progress import record_completion
        lesson = Activity.objects.filter(kind=Activity.Kind.LESSON).first()
        pending = self.make_applicant("p@example.org")
        self.client.force_login(pending)
        r = self.client.post(f"/en/activity/{lesson.slug}/done/", follow=True)
        self.assertContains(r, "This was practice")
        self.assertFalse(Attempt.objects.filter(user=pending).exists())
        accepted = self.make_applicant("ok@example.org", application_status=User.Application.ACCEPTED)
        self.assertIsNotNone(record_completion(accepted, lesson))
        self.assertIsNotNone(record_completion(self.facilitator, lesson))  # team can test the path

    def test_mentor_and_minecraft_are_for_the_pilot_group(self):
        from learning.models import Activity, MinecraftSession
        pending = self.make_applicant()
        self.client.force_login(pending)
        r = self.client.get("/en/mentor/")
        self.assertContains(r, "with an approved account to unlock your certificate and ask for a consultation")
        self.assertNotContains(r, 'name="role"')
        session = MinecraftSession.objects.create(
            activity=Activity.objects.get(kind=Activity.Kind.MINECRAFT),
            starts_at=timezone.now() + timedelta(days=3), place="Online", join_instructions="Code 1234")
        self.client.post(f"/en/minecraft-session/{session.pk}/register/")
        self.assertFalse(session.registered.filter(pk=pending.pk).exists())


class JoinFormTests(TestCase):
    """Sign-up form details asked for by the owner on 20 Dec 2026: password typed twice, a
    show/hide button, several goals, and an explanation of the invite code."""

    PASSWORD = "apricot-river-7"

    def data(self, **extra):
        data = {"display_name": "Ani", "email": "ani@example.org", "password": self.PASSWORD,
                "password_confirm": self.PASSWORD, "preferred_language": "en",
                "goals": ["work", "citizenship"], "is_adult": "on", "consent": "on"}
        data.update(extra)
        return data

    def test_page_has_confirm_field_hidden_eye_buttons_and_invite_explanation(self):
        r = self.client.get("/en/join/")
        self.assertContains(r, 'name="password_confirm"')
        self.assertContains(r, "What would you like help with?")
        self.assertNotContains(r, "help with first")
        self.assertContains(r, 'type="checkbox" name="goals"', count=3)
        # One eye per password field, hidden until static/js/forms.js reveals it.
        self.assertContains(r, 'data-reveal="id_password"')
        self.assertContains(r, 'data-reveal="id_password_confirm"')
        self.assertContains(r, 'aria-pressed="false" aria-label="Show password"', count=2)
        self.assertContains(r, "The code puts you in your group")
        self.assertContains(r, "js/forms.js")

    def test_passwords_that_differ_are_refused(self):
        r = self.client.post("/en/join/", self.data(password_confirm="apricot-river-8"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "The two passwords are not the same")
        self.assertFalse(User.objects.filter(email="ani@example.org").exists())

    def test_confirm_password_is_required(self):
        r = self.client.post("/en/join/", self.data(password_confirm=""))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(email="ani@example.org").exists())

    def test_several_goals_are_saved_in_a_fixed_order(self):
        self.client.post("/en/join/", self.data())
        user = User.objects.get(email="ani@example.org")
        self.assertEqual(user.goals, "citizenship,work")
        self.assertEqual(user.goal_list, ["citizenship", "work"])
        self.assertEqual(user.get_goals_display(), "Preparing for the citizenship test, Job interviews")
        self.assertTrue(user.check_password(self.PASSWORD))

    def test_at_least_one_goal_is_needed(self):
        r = self.client.post("/en/join/", self.data(goals=[]))
        self.assertContains(r, "Please choose at least one.")
        self.assertFalse(User.objects.filter(email="ani@example.org").exists())

    def test_unknown_goal_is_refused(self):
        r = self.client.post("/en/join/", self.data(goals=["business"]))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(email="ani@example.org").exists())

    def test_learner_can_change_her_goals_on_her_account_page(self):
        user = User.objects.create_user(email="b@example.org", password=self.PASSWORD,
                                        display_name="B", goals="work", email_verified_at=timezone.now())
        self.client.force_login(user)
        r = self.client.get("/en/account/")
        self.assertContains(r, 'name="profile-goals" value="work"')
        self.client.post("/en/account/", {"save_profile": "1", "profile-display_name": "B",
                                          "profile-preferred_language": "en",
                                          "profile-goals": ["everyday", "work"]})
        user.refresh_from_db()
        self.assertEqual(user.goals, "work,everyday")

    def test_i_agree_links_to_the_privacy_notice_in_her_language(self):
        r = self.client.get("/en/join/")
        self.assertContains(r, 'and <a href="/en/privacy/" target="_blank" rel="noopener">I agree')
        r = self.client.get("/ru/join/")
        self.assertContains(r, '<a href="/ru/privacy/" target="_blank" rel="noopener">согласна')
        r = self.client.get("/hy/join/")
        self.assertContains(r, 'href="/hy/privacy/"')

    def test_tree_is_decorative_on_log_in_and_join(self):
        for page in ("login", "join"):
            r = self.client.get(f"/en/{page}/")
            self.assertContains(r, '<div class="auth-art" aria-hidden="true">')
            self.assertContains(r, "data-motion")  # movement can always be stopped

    def test_join_keeps_every_question_in_three_parts(self):
        r = self.client.get("/en/join/?next=/en/learn/")
        self.assertContains(r, "data-part", count=3)
        for name in ("display_name", "email", "password", "password_confirm", "preferred_language",
                     "goals", "invite_code", "is_adult", "consent"):
            self.assertContains(r, f'name="{name}"')
        self.assertContains(r, '<input type="hidden" name="next" value="/en/learn/">')

    def test_pilot_notice_has_centred_title_and_italic_text(self):
        r = self.client.get("/en/join/")
        self.assertContains(r, '<div class="notice info pilot-notice">')
        self.assertContains(r, "<h2>HERworld is in its pilot phase</h2>")


class GoalAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser(email="boss@example.org", password="team-pass-123",
                                                 display_name="Boss")
        now = timezone.now()
        User.objects.create_user(email="both@example.org", password="x-pass-1234", display_name="Both",
                                 goals="citizenship,work", email_verified_at=now)
        User.objects.create_user(email="talk@example.org", password="x-pass-1234", display_name="Talk",
                                 goals="everyday", email_verified_at=now)

    def test_goal_filter_finds_people_with_several_goals(self):
        self.client.force_login(self.boss)
        r = self.client.get("/admin/accounts/pilotapplication/", {"goal": "work", "decision": "all"})
        self.assertContains(r, "both@example.org")
        self.assertNotContains(r, "talk@example.org")
        self.assertContains(r, "Preparing for the citizenship test, Job interviews")

    def test_user_change_page_saves_goals(self):
        self.client.force_login(self.boss)
        user = User.objects.get(email="talk@example.org")
        r = self.client.get(f"/admin/accounts/user/{user.pk}/change/")
        self.assertContains(r, 'name="goals"')


class BrokenEmailBackend:
    """An email backend whose server is down, to test that a decision survives a failed send."""

    def __init__(self, *args, **kwargs):
        pass

    def send_messages(self, messages):
        raise ConnectionError("SMTP server unreachable")


@override_settings(EMAIL_READY=False)
class NoEmailServiceTests(TestCase):
    """Online before the email service exists (owner's order, 30 Dec 2026): nobody waits for a code."""

    def test_registration_and_reset_say_opens_soon_and_create_nothing(self):
        for url in ("/en/join/", "/en/join/confirm/", "/en/password-reset/"):
            self.assertContains(self.client.get(url), "Registration opens soon")
        self.client.post("/en/join/", {
            "display_name": "Ani", "email": "ani@example.org", "password": "apricot-river-7",
            "password_confirm": "apricot-river-7", "preferred_language": "en", "goals": ["work"],
            "is_adult": "on", "consent": "on"})
        self.assertFalse(User.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_the_team_can_log_in(self):
        User.objects.create_superuser(username="mame", email="team@example.org", password="apricot-river-7")
        r = self.client.post("/en/login/", {"identifier": "team@example.org", "password": "apricot-river-7"})
        self.assertRedirects(r, "/team/dashboard/")


class EmailDesignTests(TestCase):
    """Every email has a designed version and a plain-text one carrying the same essentials."""

    def html(self):
        content, mimetype = mail.outbox[-1].alternatives[0]
        self.assertEqual(mimetype, "text/html")
        self.assertIn("http://localhost:8000/static/img/email-header.png", content)
        self.assertIn('alt="HERworld"', content)  # shown when the email app blocks pictures
        return content

    def make_user(self, **extra):
        return User.objects.create_user(email="nare@example.org", password="apricot-river-7",
                                        email_verified_at=timezone.now(), **extra)

    def test_header_picture_exists(self):
        self.assertIsNotNone(finders.find("img/email-header.png"))

    def test_code_email_in_three_languages(self):
        for lang, hello in (("en", "Hello Nare,"), ("ru", "Здравствуйте, Nare!"), ("hy", "Բարև, Nare,")):
            with self.subTest(lang):
                self.client.post(f"/{lang}/join/", {
                    "display_name": "Nare", "email": f"{lang}@example.org", "password": "apricot-river-7",
                    "password_confirm": "apricot-river-7", "preferred_language": lang, "goals": ["work"],
                    "is_adult": "on", "consent": "on"})
                html = self.html()
                code = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
                self.assertIn(f">{code}<", html)
                self.assertIn(f'lang="{lang}"', html)
                self.assertIn(hello, html)
                self.assertIn(hello, mail.outbox[-1].body)

    def test_application_emails_link_to_login_in_both_versions(self):
        user = self.make_user(display_name="Nare", preferred_language="ru")
        for status in (User.Application.ACCEPTED, User.Application.WAITLISTED):
            with self.subTest(status):
                user.application_status = status
                self.assertTrue(send_application_result(user))
                self.assertIn('href="http://localhost:8000/ru/login/"', self.html())
                self.assertIn("http://localhost:8000/ru/login/", mail.outbox[-1].body)

    def test_password_reset_button_opens_the_same_link_as_the_text(self):
        self.make_user(display_name="Nare")
        self.client.post("/en/password-reset/", {"email": "nare@example.org"})
        link = re.search(r"http://\S+", mail.outbox[-1].body).group(0)
        self.assertIn(f'href="{link}"', self.html())
        self.assertEqual(self.client.get(link, follow=True).status_code, 200)

    def test_name_is_escaped_in_html_and_readable_in_text(self):
        user = self.make_user(display_name="D'Arc <b>", preferred_language="en",
                              application_status=User.Application.ACCEPTED)
        send_application_result(user)
        self.assertIn("Hello D'Arc <b>,", mail.outbox[-1].body)
        self.assertNotIn("<b>", self.html())
