from django import forms
from django.conf import settings
from django.contrib.auth import authenticate, password_validation
from django.core.validators import validate_email
from django.utils.translation import gettext_lazy as _

from .models import InviteCode, User, looks_like_email, normalize_phone


class IdentifierMixin:
    def clean_identifier_value(self, value):
        value = (value or "").strip()
        if looks_like_email(value):
            validate_email(value)
            return "email", value.lower()
        phone = normalize_phone(value)
        if len(phone.lstrip("+")) < 8:
            raise forms.ValidationError(_("Please enter a valid email address or phone number."))
        return "phone", phone


class RegisterForm(IdentifierMixin, forms.Form):
    display_name = forms.CharField(
        label=_("What should we call you?"), max_length=80,
        help_text=_("Your first name or a nickname is enough."),
        widget=forms.TextInput(attrs={"autocomplete": "given-name"}),
    )
    identifier = forms.CharField(
        label=_("Email or phone number"), max_length=120,
        help_text=_("You will use this to log in. Example: 091 23 45 67"),
        widget=forms.TextInput(attrs={"autocomplete": "username", "inputmode": "email"}),
    )
    password = forms.CharField(
        label=_("Create a password"), strip=False,
        help_text=_("At least 8 characters. Write it down somewhere safe."),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    preferred_language = forms.ChoiceField(label=_("Language"), choices=settings.LANGUAGES)
    goal = forms.ChoiceField(
        label=_("What would you like help with first?"), choices=User.Goal.choices,
        widget=forms.RadioSelect,
    )
    invite_code = forms.CharField(
        label=_("Invite code (if a facilitator gave you one)"), max_length=12, required=False,
    )
    is_adult = forms.BooleanField(label=_("I am 18 years old or older."))
    consent = forms.BooleanField(
        label=_("I have read how HERworld uses my information and I agree."),
    )

    def clean_identifier(self):
        kind, value = self.clean_identifier_value(self.cleaned_data["identifier"])
        lookup = {"email__iexact": value} if kind == "email" else {"phone": value}
        if User.objects.filter(**lookup).exists():
            raise forms.ValidationError(_("An account already exists with this email or phone. Try logging in."))
        self.identifier_kind = kind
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
        return cleaned


class LoginForm(forms.Form):
    identifier = forms.CharField(
        label=_("Email or phone number"), max_length=120,
        widget=forms.TextInput(attrs={"autocomplete": "username", "autofocus": True}),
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
                    _("We could not find this email/phone and password together. Please try again.")
                )
        return cleaned


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["display_name", "preferred_language", "goal"]
        labels = {"goal": _("What would you like help with first?")}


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
