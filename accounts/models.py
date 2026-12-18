import re
import secrets
import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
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
        extra.setdefault("is_approved", True)
        username = username or f"admin{uuid.uuid4().hex[:6]}"
        return super().create_superuser(username, email or None, password, **extra)


class User(AbstractUser):
    """A HERworld account.

    People sign in with their email OR phone number. The internal `username`
    is generated automatically and never shown.
    We deliberately do NOT store legal status, ID numbers, nationality or address.
    """

    class Role(models.TextChoices):
        LEARNER = "learner", _("Learner")
        MENTOR = "mentor", _("Mentor")
        FACILITATOR = "facilitator", _("Facilitator")
        ADMIN = "admin", _("Admin")

    class Goal(models.TextChoices):
        PAPERWORK = "paperwork", _("Getting documents and paperwork done")
        WORK = "work", _("Finding a job")
        BUSINESS = "business", _("Starting my own business")
        LANGUAGE = "language", _("Speaking Armenian in daily life")
        DIGITAL = "digital", _("Using phones and computers with confidence")

    email = models.EmailField(_("email"), unique=True, null=True, blank=True)
    phone = models.CharField(_("phone"), max_length=20, unique=True, null=True, blank=True)
    display_name = models.CharField(_("preferred name"), max_length=80)
    preferred_language = models.CharField(
        _("language"), max_length=5, choices=settings.LANGUAGES, default=settings.LANGUAGE_CODE
    )
    role = models.CharField(_("role"), max_length=20, choices=Role.choices, default=Role.LEARNER)
    goal = models.CharField(_("main goal"), max_length=20, choices=Goal.choices, blank=True)
    cohort = models.CharField(_("cohort"), max_length=60, blank=True, help_text=_("Filled from the invite code."))
    is_approved = models.BooleanField(
        _("approved by the team"), default=False,
        help_text=_("Approved learners can request a mentor and receive a certificate."),
    )
    approved_at = models.DateTimeField(_("approved on"), null=True, blank=True)
    consent_at = models.DateTimeField(_("privacy consent given on"), null=True, blank=True)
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
    def is_team(self):
        return self.role in (self.Role.FACILITATOR, self.Role.ADMIN) or self.is_staff

    def approve(self):
        self.is_approved = True
        self.approved_at = timezone.now()
        self.save(update_fields=["is_approved", "approved_at"])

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
