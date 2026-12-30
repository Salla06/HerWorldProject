"""Sends the site's emails: a designed HTML version and a plain-text one with the same words."""
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import translation


def send_designed(to, language, base, context, *, reply_to=None, headers=None):
    """Send one designed email to the address `to`, written in `language`.

    `base` names three templates: `<base>_subject.txt`, `<base>_email.txt`, `<base>_email.html`.
    Errors from the mail server are left to the caller, which knows what to tell her or the team.
    """
    context = {"SITE_URL": settings.SITE_URL, **context}
    with translation.override(language):
        subject = render_to_string(f"{base}_subject.txt", context).strip()
        text = render_to_string(f"{base}_email.txt", context)
        html = render_to_string(f"{base}_email.html", context)
    email = EmailMultiAlternatives(subject, text, None, [to], reply_to=reply_to, headers=headers)
    email.attach_alternative(html, "text/html")
    email.send()


def send_to_user(user, base, context):
    """Email `user` in the language she chose (see `send_designed`)."""
    send_designed(user.email, user.preferred_language, base, {"user": user, **context})
