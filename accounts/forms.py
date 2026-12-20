from django import forms
from django.conf import settings
from django.contrib.auth import authenticate, password_validation
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext, gettext_lazy as _

from .models import InviteCode, User


class GoalsField(forms.MultipleChoiceField):
    """Tick one or more goals. Gives back the text stored in User.goals ("citizenship,work")."""

    widget = forms.CheckboxSelectMultiple

    def __init__(self, **kwargs):
        kwargs.setdefault("label", _("What would you like help with?"))
        kwargs.setdefault("help_text", _("Choose one or more."))
        kwargs.setdefault("error_messages", {"required": _("Please choose at least one.")})
        super().__init__(choices=User.Goal.choices, **kwargs)

    def prepare_value(self, value):
        # A saved account holds the comma-joined text; the checkboxes need a list.
        if isinstance(value, str):
            return [v for v in value.split(",") if v]
        return value

    def clean(self, value):
        chosen = super().clean(value)
        # Saved in the order of the choices, so the same goals always read the same way.
        return ",".join(v for v, _label in User.Goal.choices if v in chosen)


class RegisterForm(forms.Form):
    display_name = forms.CharField(
        label=_("What should we call you?"), max_length=80,
        help_text=_("Your first name or a nickname is enough."),
        widget=forms.TextInput(attrs={"autocomplete": "given-name"}),
    )
    email = forms.EmailField(
        label=_("Email address"), max_length=254,
        help_text=_("We will send you a code to confirm it. You will use it to log in."),
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    password = forms.CharField(
        label=_("Create a password"), strip=False,
        help_text=_("At least 8 characters. Write it down somewhere safe."),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    password_confirm = forms.CharField(
        label=_("Confirm your password"), strip=False,
        help_text=_("Type the same password again, so we are sure there is no typing mistake."),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    preferred_language = forms.ChoiceField(label=_("Language"), choices=settings.LANGUAGES)
    goals = GoalsField()
    invite_code = forms.CharField(
        label=_("Invite code (if a facilitator gave you one)"), max_length=12, required=False,
        help_text=_("Optional. Some partner organisations run HERworld with a group of women and "
                    "give them a code. The code puts you in your group, so your facilitator can "
                    "follow your progress. No code? Leave it empty: you can apply without one."),
    )
    is_adult = forms.BooleanField(label=_("I am 18 years old or older."))
    consent = forms.BooleanField(
        label=_("I have read how HERworld uses my information and I agree."),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # "I agree" links to the privacy notice she is agreeing to (owner's request, 21 Dec 2026).
        # Built here, per request, so the link and text follow the page's language. It opens in a
        # new tab so that what she has already typed in the form is not lost.
        link = format_html(
            '<a href="{}" target="_blank" rel="noopener">{}<span class="visually-hidden"> ({})</span></a>',
            reverse("core:privacy"), gettext("I agree"), gettext("opens in a new tab"),
        )
        self.fields["consent"].label = format_html(
            gettext("I have read how HERworld uses my information and {agree}."), agree=link)

    def clean_email(self):
        value = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise forms.ValidationError(
                _("An account already exists with this email. Try logging in, or reset your password.")
            )
        return value

    def clean_invite_code(self):
        code = (self.cleaned_data.get("invite_code") or "").strip().upper()
        if not code:
            return None
        invite = InviteCode.objects.filter(code=code).first()
        if not invite or not invite.is_valid():
            raise forms.ValidationError(_("This invite code is not valid. Check it, or leave it empty."))
        return invite

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        if password:
            try:
                password_validation.validate_password(password)
            except forms.ValidationError as e:
                self.add_error("password", e)
            confirm = cleaned.get("password_confirm")
            if confirm and confirm != password:
                self.add_error("password_confirm", _("The two passwords are not the same. Please type them again."))
        return cleaned


class LoginForm(forms.Form):
    # Named "identifier" (not "email") because the backend and the lockout also accept the
    # internal username of team accounts created from the command line.
    identifier = forms.CharField(
        label=_("Email address"), max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}),
    )
    password = forms.CharField(
        label=_("Password"), strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        identifier, password = cleaned.get("identifier"), cleaned.get("password")
        if identifier and password:
            self.user = authenticate(self.request, identifier=identifier, password=password)
            if self.user is None:
                raise forms.ValidationError(
                    _("We could not find this email and password together. Please try again.")
                )
        return cleaned


class VerifyCodeForm(forms.Form):
    code = forms.CharField(
        label=_("Your 6-digit code"), max_length=12,
        widget=forms.TextInput(attrs={
            "autocomplete": "one-time-code", "inputmode": "numeric", "autofocus": True,
            "pattern": r"[0-9 ]*", "class": "code-input",
        }),
    )

    def clean_code(self):
        code = "".join(ch for ch in self.cleaned_data["code"] if ch.isdigit())
        if len(code) != 6:
            raise forms.ValidationError(_("The code has 6 digits. Please check it and try again."))
        return code


class ProfileForm(forms.ModelForm):
    goals = GoalsField()

    class Meta:
        model = User
        fields = ["display_name", "preferred_language", "goals"]


class DeleteAccountForm(forms.Form):
    password = forms.CharField(
        label=_("Type your password to confirm"), strip=False, widget=forms.PasswordInput,
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        if not self.user.check_password(self.cleaned_data["password"]):
            raise forms.ValidationError(_("This password is not correct."))
        return self.cleaned_data["password"]
