"""The "Contact us" form: stores the message and sends one automatic reply.

The form is public, so anyone can type anyone's address in it. That is why the automatic reply:
- never repeats what was typed (name, message): the site cannot be used to send someone else's words;
- is limited per address and per day, which also protects the emails learners depend on (sign-up codes and
  password resets share the same daily allowance at the email provider).
Over a limit, the message is still stored for the team; only the automatic reply is skipped.
"""
import hashlib
import logging
import uuid
from datetime import timedelta

from django import forms
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy

from accounts.emails import send_designed

from .models import Feedback

logger = logging.getLogger(__name__)

REPLIES_PER_ADDRESS = 3  # in 24 hours
REPLIES_PER_DAY = 100    # in 24 hours, all addresses together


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
    return feedback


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
