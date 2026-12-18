"""Security tests for accounts: admin privilege boundaries and the login lockout."""
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase, override_settings

from accounts.models import User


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
        User.objects.create_user(email="ani@example.org", password="apricot-river-7", display_name="Ani")
        User.objects.create_user(phone="091 23 45 67", password="apricot-river-7", display_name="Mariam")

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
        r = self.login("091 23 45 67", "apricot-river-7")  # same IP, other person
        self.assertEqual(r.status_code, 302)

    def test_phone_typed_differently_counts_as_the_same_account(self):
        for i, typed in enumerate(["091 23 45 67", "+374 91 23 45 67", "091-23-45-67",
                                   "37491234567", "0037491234567", "091234567"]):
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
