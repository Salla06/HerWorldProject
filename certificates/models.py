import secrets

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def make_code():
    alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
    raw = "".join(secrets.choice(alphabet) for _ in range(10))
    return f"HW-{raw[:5]}-{raw[5:]}"


class Certificate(models.Model):
    """Issued by the server, so it cannot be edited. Anyone can check it with its code."""

    class Kind(models.TextChoices):
        AREAS = "areas", _("Four learning areas")
        # No longer given since 31 Dec 2026 (owner's decision). Those already given stay valid with their own text.
        PATHWAY = "pathway", _("HERworld path (old)")
        ACADEMY = "academy", _("HERworld Academy (old)")

    kind = models.CharField(_("certificate"), max_length=10, choices=Kind.choices, default=Kind.AREAS)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="certificates")
    name_on_certificate = models.CharField(_("name on the certificate"), max_length=120)
    name_in_armenian = models.CharField(
        _("name in Armenian letters"), max_length=120, blank=True,
        help_text=_("For the Armenian half of the certificate. Empty = the name above."))
    code = models.CharField(_("verification code"), max_length=20, unique=True, default=make_code)
    issued_on = models.DateField(_("issued on"), default=timezone.localdate)
    is_revoked = models.BooleanField(_("revoked"), default=False)

    class Meta:
        verbose_name = _("certificate")
        verbose_name_plural = _("certificates")

    def __str__(self):
        return f"{self.name_on_certificate} · {self.code}"

    @property
    def public_name(self):
        """What the public check page shows: the first name only.

        Anyone holding the code can open the check page, so it confirms the certificate without
        publishing the holder's full name (decided by the project owner, Dec 2026). The PDF the
        learner downloads still carries the full name.
        """
        parts = self.name_on_certificate.split()
        return parts[0] if parts else ""

    def get_verify_url(self):
        return reverse("certificates:verify", args=[self.code])
