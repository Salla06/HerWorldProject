from django import forms
from django.utils.translation import gettext_lazy as _

from .models import MentorRequest

# The three specialists she can ask for, with what each helps with (project lead's spec).
ROLES = [
    (MentorRequest.Topic.HR, _("Review my CV or practise an interview")),
    (MentorRequest.Topic.SOCIAL_WORKER, _("Find a service or prepare for an appointment")),
    (MentorRequest.Topic.TEACHER, _("Choose a course or plan my studies")),
]

MESSAGE_MAX = 1000


class MentorRequestForm(forms.Form):
    """Mentor request sent through the site (owner's decision, 21 Dec 2026).

    Only the specialist is required. The message is optional and short; the page warns her not to
    write documents or other sensitive details, because the team reads it in the admin.
    """

    role = forms.ChoiceField(choices=[(str(v), MentorRequest.Topic(v).label) for v, _what in ROLES],
                             widget=forms.RadioSelect,
                             error_messages={"required": _("Choose who you would like to speak with."),
                                             "invalid_choice": _("Choose who you would like to speak with.")})
    message = forms.CharField(required=False, max_length=MESSAGE_MAX, strip=True,
                              widget=forms.Textarea(attrs={"rows": 5, "maxlength": MESSAGE_MAX}),
                              label=_("Anything the team should know? (optional)"),
                              help_text=_("For example what you want to work on and when you are free. "
                                          "Please do not write document numbers, your address or your legal status."))
