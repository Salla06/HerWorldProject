from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .models import looks_like_email


class EmailOrPhoneBackend(ModelBackend):
    """Log in with an email address (or a team account's internal username) and a password.

    The class keeps its old name because it is stored in existing sessions. Phone login was
    removed with email-only sign-up (2026-12-18).

    This backend does NOT check that the email is confirmed: the login view does, so that it
    can send the person to the code page instead of saying "wrong password".
    """

    def authenticate(self, request, identifier=None, password=None, username=None, **kwargs):
        identifier = identifier or username
        if not identifier or not password:
            return None
        User = get_user_model()
        try:
            if looks_like_email(identifier):
                user = User.objects.get(email__iexact=identifier.strip())
            else:
                user = User.objects.get(username=identifier.strip())  # admin accounts
        except User.DoesNotExist:
            User().set_password(password)  # same timing whether or not the account exists
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
