import re
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def normalize_phone(value: str) -> str:
    """Turn the many ways people type an Armenian number into one form: +374XXXXXXXX.

    Examples: "091 23 45 67" -> "+37491234567", "0037491234567" -> "+37491234567".
    Numbers from other countries are kept as typed (digits with a leading +).
    """
    digits = re.sub(r"[^\d+]", "", value or "")
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    if digits.startswith("+"):
        return "+" + re.sub(r"\D", "", digits)
    if digits.startswith("374") and len(digits) == 11:
        return "+" + digits
    if digits.startswith("0") and len(digits) == 9:
        return "+374" + digits[1:]
    if len(digits) == 8:
        return "+374" + digits
    return digits


def looks_like_email(value: str) -> bool:
    return "@" in (value or "")


class HerworldUserManager(UserManager):
    def create_user(self, username=None, email=None, password=None, **extra):
        username = username or f"u{uuid.uuid4().hex[:12]}"
        return super().create_user(username, email or None, password, **extra)

    def create_superuser(self, username=None, email=None, password=None, **extra):
        extra.setdefault("role", User.Role.ADMIN)
        # Superusers are created from the command line by the team: nothing to verify.
        extra.setdefault("email_verified_at", timezone.now())
        username = username or f"admin{uuid.uuid4().hex[:6]}"
        return super().create_superuser(username, email or None, password, **extra)


class User(AbstractUser):
    """A HERworld account.

    People sign up and log in with their email address and a password. The account can only be
    used once the email address is confirmed with a 6-digit code (see EmailVerification).
    The internal `username` is generated automatically and never shown.

    `phone` is no longer collected (email-only sign-up since 2026-12-18). The column is kept so
    that no existing data is lost; it can be dropped in a later migration once confirmed empty.
    We deliberately do NOT store legal status, ID numbers, nationality or address.
    """

    class Role(models.TextChoices):
        LEARNER = "learner", _("Learner")
        MENTOR = "mentor", _("Mentor")
        FACILITATOR = "facilitator", _("Facilitator")
        ADMIN = "admin", _("Admin")

    class Goal(models.TextChoices):
        # The three goals of the project lead's programme (19 Dec 2026), one per activity that
        # counts for the certificate. Accounts created before then may still hold an older value
        # (paperwork, business, language, digital); it is kept as it is and shown as stored.
        CITIZENSHIP = "citizenship", _("Preparing for the citizenship test")
        WORK = "work", _("Job interviews")
        EVERYDAY = "everyday", _("Everyday conversations")

    class Application(models.TextChoices):
        """Where her application to the pilot stands (decided by the owner on 20 Dec 2026).

        Signing up is an application to join the pilot group. The team decides in the admin
        ("Pilot applications") and the site emails her the result. Only accepted participants have
        their progress saved and can get a certificate, a mentor or a Minecraft place; everyone
        else can still practise. HERworld opens to every woman after the pilot.
        """
        PENDING = "pending", _("Waiting for a decision")
        ACCEPTED = "accepted", _("Accepted")
        WAITLISTED = "waitlisted", _("Waitlisted (pilot in progress)")

    email = models.EmailField(_("email"), unique=True, null=True, blank=True)
    phone = models.CharField(_("phone"), max_length=20, unique=True, null=True, blank=True)
    display_name = models.CharField(_("preferred name"), max_length=80)
    preferred_language = models.CharField(
        _("language"), max_length=5, choices=settings.LANGUAGES, default=settings.LANGUAGE_CODE
    )
    role = models.CharField(_("role"), max_length=20, choices=Role.choices, default=Role.LEARNER)
    # Several goals can be chosen (owner's request, 20 Dec 2026). Stored as the Goal values joined
    # with commas, e.g. "citizenship,work": a plain text column works the same on SQLite and
    # PostgreSQL and can be filtered with goals__contains (no value is part of another).
    # Read it with goal_list / get_goals_display(), never by splitting it yourself.
    goals = models.CharField(_("goals"), max_length=100, blank=True)
    cohort = models.CharField(_("cohort"), max_length=60, blank=True, help_text=_("Filled from the invite code."))
    email_verified_at = models.DateTimeField(
        _("email confirmed on"), null=True, blank=True,
        help_text=_("Empty until the person enters the code sent to her email. "
                    "Accounts without a confirmed email cannot log in."),
    )
    consent_at = models.DateTimeField(_("privacy consent given on"), null=True, blank=True)
    application_status = models.CharField(
        _("pilot application"), max_length=12, choices=Application.choices, default=Application.PENDING,
        help_text=_("Change it with the Accept or Waitlist actions in Pilot applications, "
                    "so that she receives the email."),
    )
    application_decided_at = models.DateTimeField(_("decided on"), null=True, blank=True)
    application_decided_by = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name=_("decided by"),
    )
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False,
                                 help_text=_("Pseudonymous ID used in exports."))

    objects = HerworldUserManager()
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = _("participant / team member")
        verbose_name_plural = _("participants & team")

    def __str__(self):
        return self.display_name or self.email or self.phone or self.username

    @property
    def contact(self):
        return self.email or self.phone or ""

    @property
    def goal_list(self):
        return [g for g in (self.goals or "").split(",") if g]

    def get_goals_display(self):
        """Her goals in words, in the current language. Older values are shown as stored."""
        labels = dict(self.Goal.choices)
        return ", ".join(str(labels.get(g, g)) for g in self.goal_list)

    @property
    def is_team(self):
        return self.role in (self.Role.FACILITATOR, self.Role.ADMIN) or self.is_staff

    @property
    def is_participant(self):
        """True if her progress is saved: an accepted pilot participant, or a team account."""
        return self.application_status == self.Application.ACCEPTED or self.is_team

    @property
    def is_email_verified(self):
        return self.email_verified_at is not None

    def mark_email_verified(self):
        if not self.email_verified_at:
            self.email_verified_at = timezone.now()
            self.save(update_fields=["email_verified_at"])

    def save(self, *args, **kwargs):
        if self.phone:
            self.phone = normalize_phone(self.phone)
        if self.email:
            self.email = self.email.strip().lower()
        if not self.email:
            self.email = None
        if not self.phone:
            self.phone = None
        if not self.username:
            self.username = f"u{uuid.uuid4().hex[:12]}"
        super().save(*args, **kwargs)


def generate_code():
    alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L confusion
    return "".join(secrets.choice(alphabet) for _ in range(6))


class PilotApplication(User):
    """The same accounts as User, listed in the admin as pilot applications.

    A proxy model (no table of its own) so that the team gets a short list with only what they
    need to decide (name, email, goals, date) and its own permission, separate from full account
    editing.
    """

    class Meta:
        proxy = True
        verbose_name = _("pilot application")
        verbose_name_plural = _("pilot applications")


class InviteCode(models.Model):
    """Given by a facilitator so a pilot participant is approved immediately."""

    code = models.CharField(_("code"), max_length=12, unique=True, default=generate_code)
    cohort = models.CharField(_("cohort"), max_length=60, help_text=_("e.g. Pilot 1 – Yerevan"))
    uses_left = models.PositiveIntegerField(_("uses left"), default=30)
    expires_on = models.DateField(_("expires on"), null=True, blank=True)
    note = models.CharField(_("note"), max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("invite code")
        verbose_name_plural = _("invite codes")

    def __str__(self):
        return f"{self.code} ({self.cohort})"

    def is_valid(self):
        if self.uses_left <= 0:
            return False
        if self.expires_on and self.expires_on < timezone.localdate():
            return False
        return True


class EmailVerification(models.Model):
    """The 6-digit code that confirms a new account's email address.

    One active code per person: asking for a new one replaces the old one.
    Security rules future changes must keep:
    - Only a keyed hash of the code is stored (salted with SECRET_KEY), never the code itself.
    - A code stops working after CODE_LIFETIME or MAX_ATTEMPTS wrong tries, so the
      1,000,000 possible codes cannot be guessed.
    - The verify page is only reachable after giving the right email AND password (sign-up or
      login), so nobody can confirm an address for an account they do not control.
    """

    CODE_LIFETIME = timedelta(hours=24)
    MAX_ATTEMPTS = 5
    RESEND_AFTER = timedelta(seconds=60)

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="email_verification")
    code_hash = models.CharField(max_length=64)
    sent_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = _("email confirmation code")
        verbose_name_plural = _("email confirmation codes")

    @staticmethod
    def _hash(user_id, code):
        return salted_hmac("herworld.email-verification", f"{user_id}:{code}").hexdigest()

    @classmethod
    def issue(cls, user):
        """Create a fresh code for `user`, replacing any older one. Returns the plain code."""
        code = f"{secrets.randbelow(10**6):06d}"
        cls.objects.update_or_create(user=user, defaults={
            "code_hash": cls._hash(user.pk, code), "sent_at": timezone.now(), "attempts": 0,
        })
        return code

    @property
    def is_expired(self):
        return timezone.now() > self.sent_at + self.CODE_LIFETIME

    @property
    def is_used_up(self):
        return self.attempts >= self.MAX_ATTEMPTS

    @property
    def can_resend(self):
        return timezone.now() >= self.sent_at + self.RESEND_AFTER

    def matches(self, code):
        """Count the try and say whether `code` is right. Wrong, expired or used-up -> False."""
        if self.is_expired or self.is_used_up:
            return False
        self.attempts += 1
        self.save(update_fields=["attempts"])
        code = re.sub(r"\D", "", code or "")
        return constant_time_compare(self.code_hash, self._hash(self.user_id, code))
