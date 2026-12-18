from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .models import looks_like_email, normalize_phone


class EmailOrPhoneBackend(ModelBackend):
    """Log in with an email address or a phone number, plus a password."""

    def authenticate(self, request, identifier=None, password=None, username=None, **kwargs):
        identifier = identifier or username
        if not identifier or not password:
            return None
        User = get_user_model()
        try:
            if looks_like_email(identifier):
                user = User.objects.get(email__iexact=identifier.strip())
            else:
                user = (User.objects.filter(phone=normalize_phone(identifier)).first()
                        or User.objects.get(username=identifier.strip()))  # admin accounts
        except User.DoesNotExist:
            User().set_password(password)  # same timing whether or not the account exists
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
