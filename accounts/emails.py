"""Sends the site's emails: a designed HTML version and a plain-text one with the same words."""
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import translation


def send_to_user(user, base, context):
    """Email `user` in the language she chose.

    `base` names three templates: `<base>_subject.txt`, `<base>_email.txt`, `<base>_email.html`.
    Errors from the mail server are left to the caller, which knows what to tell her or the team.
    """
    context = {"user": user, "SITE_URL": settings.SITE_URL, **context}
    with translation.override(user.preferred_language):
        subject = render_to_string(f"{base}_subject.txt", context).strip()
        text = render_to_string(f"{base}_email.txt", context)
        html = render_to_string(f"{base}_email.html", context)
    send_mail(subject, text, None, [user.email], html_message=html)
