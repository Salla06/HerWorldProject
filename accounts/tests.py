"""Security tests for accounts: admin privilege boundaries, login lockout, email confirmation."""
import re
from datetime import timedelta

from django.contrib.auth.models import Group
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import EmailVerification, User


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
                "preferred_language": user.preferred_language, "goal": user.goal, "role": user.role,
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
            "display_name": "Nare", "email": email, "password": self.PASSWORD,
            "preferred_language": lang, "goal": "work", "is_adult": "on", "consent": "on"})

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
