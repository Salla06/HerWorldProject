"""Emails about a pilot application (accepted or waitlisted).

Sent from the admin actions in PilotApplicationAdmin, in the language she chose. A failed send
never undoes the decision: the admin shows how many emails failed and the team can run the same
action again to resend.
"""
import logging

from django.conf import settings
from django.urls import reverse
from django.utils import translation

from .emails import send_to_user

logger = logging.getLogger(__name__)

TEMPLATES = {
    "accepted": "accounts/application_accepted",
    "waitlisted": "accounts/application_waitlisted",
}


def send_application_result(user):
    """Email `user` the team's decision. Returns True if the email was handed to the mail server."""
    base = TEMPLATES.get(user.application_status)
    if base is None or not user.email or not settings.EMAIL_READY:
        return False
    with translation.override(user.preferred_language):
        login_url = settings.SITE_URL + reverse("accounts:login")
    try:
        send_to_user(user, base, {"login_url": login_url})
    except Exception:
        # Never log the address: the user id is enough to find her in the admin.
        logger.exception("Could not send the application result email to user %s", user.pk)
        return False
    return True
