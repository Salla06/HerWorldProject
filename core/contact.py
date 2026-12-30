"""The "Contact us" form: stores the message, sends one automatic reply and tells the team.

The form is public, so anyone can type anyone's address in it. That is why the automatic reply:
- never repeats what was typed (name, message): the site cannot be used to send someone else's words;
- is limited per address and per day, which also protects the emails learners depend on (sign-up codes and
  password resets share the same daily allowance at the email provider).
Over a limit, the message is still stored for the team; only the email is skipped.

The team's notice holds neither the message nor who wrote it: personal data stays in the admin.
Messages are deleted after 12 months, as the privacy notice says (`delete_old_messages`).
"""
import hashlib
import logging
import uuid
from datetime import timedelta

from django import forms
from django.conf import settings
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy

from accounts.emails import send_designed

from .models import Feedback

logger = logging.getLogger(__name__)

REPLIES_PER_ADDRESS = 3  # in 24 hours
REPLIES_PER_DAY = 100    # in 24 hours, all addresses together
NOTICES_PER_DAY = 50     # in 24 hours, to the team
KEEP_DAYS = 365          # owner's decision, 30 Dec 2026


class FeedbackForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        label=gettext_lazy("How useful is HERworld for you?"), required=False, coerce=int, empty_value=None,
        choices=[(i, str(i)) for i in range(1, 6)], widget=forms.RadioSelect,
    )
    website = forms.CharField(required=False, widget=forms.HiddenInput)  # spam trap: humans leave it empty
    # New for every page load; tells a double click from a second message (see Feedback.submission_key).
    token = forms.CharField(required=False, max_length=64, widget=forms.HiddenInput, initial=lambda: uuid.uuid4().hex)

    class Meta:
        model = Feedback
        fields = ["rating", "message", "email", "name"]
        widgets = {"message": forms.Textarea(attrs={"rows": 5}),
                   "email": forms.EmailInput(attrs={"autocomplete": "email"})}
        labels = {"message": gettext_lazy("Your message"), "name": gettext_lazy("Your name (optional)"),
                  "email": gettext_lazy("Your email address (optional)")}
        help_texts = {"email": gettext_lazy("Fill it in if you would like a reply.")}


def _submission_key(data):
    if not data.get("token"):
        return None
    parts = [data["token"], data["email"], data["name"], data["message"], str(data["rating"])]
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()


def receive(form, page, language):
    """Store a valid form and send the automatic reply. Returns None if it was already received."""
    feedback = form.save(commit=False)
    feedback.page = page[:200]
    feedback.submission_key = _submission_key(form.cleaned_data)
    try:
        with transaction.atomic():
            feedback.save()
    except IntegrityError:  # the unique key: the same form sent twice, even at the same moment
        return None
    acknowledge(feedback, language)
    notify_team(feedback)
    delete_old_messages()
    return feedback


def delete_old_messages():
    """Delete messages older than 12 months. Runs at each new message and each start of the site, so
    nobody has to remember it."""
    return Feedback.objects.filter(created_at__lt=timezone.now() - timedelta(days=KEEP_DAYS)).delete()[0]


def notify_team(feedback):
    """Tell the team's inbox that a message arrived, with a link to it in the admin."""
    if not settings.CONTACT_EMAIL or not settings.EMAIL_READY:
        return False
    if Feedback.objects.filter(created_at__gte=timezone.now() - timedelta(days=1)).count() > NOTICES_PER_DAY:
        logger.warning("Team notice skipped for message %s: daily limit reached", feedback.pk)
        return False
    url = settings.SITE_URL + reverse("admin:core_feedback_change", args=[feedback.pk])
    try:
        # In English, like the admin.
        send_designed(settings.CONTACT_EMAIL, "en", "core/contact_notice", {"admin_url": url})
    except Exception as error:
        logger.error("Team notice failed for message %s (%s)", feedback.pk, type(error).__name__)
        return False
    return True


def acknowledge(feedback, language):
    """Send the automatic reply, if she left an address. A failure never loses her message."""
    if not feedback.email or not settings.EMAIL_READY:
        return False
    recent = Feedback.objects.filter(acknowledged_at__gte=timezone.now() - timedelta(days=1))
    if (recent.filter(email__iexact=feedback.email).count() >= REPLIES_PER_ADDRESS
            or recent.count() >= REPLIES_PER_DAY):
        logger.warning("Automatic reply skipped for message %s: daily limit reached", feedback.pk)
        return False
    try:
        send_designed(
            feedback.email, language, "core/contact_reply", {},
            reply_to=[settings.CONTACT_EMAIL] if settings.CONTACT_EMAIL else None,
            # Standard mark of an automatic email, so that "out of office" robots do not answer it.
            headers={"Auto-Submitted": "auto-replied"},
        )
    except Exception as error:
        # Mail server errors can contain the address, so only the kind of error is logged.
        logger.error("Automatic reply failed for message %s (%s)", feedback.pk, type(error).__name__)
        return False
    feedback.acknowledged_at = timezone.now()
    feedback.save(update_fields=["acknowledged_at"])
    return True
