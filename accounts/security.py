"""Helpers for django-axes (login lockout).

Two things matter for a fair lockout on HERworld:

1. **Which IP address is the visitor's.** In production the site runs behind Render's proxy,
   so `REMOTE_ADDR` is the proxy's address and is the same for every visitor. Using it would
   let six wrong passwords from anyone lock everyone out. The real address is the one the
   trusted proxy appended to `X-Forwarded-For`. We count `TRUSTED_PROXY_COUNT` entries from the
   right of that header; anything further left was written by the client and can be forged.

2. **Which account is being tried.** People type the same phone number many ways
   ("091 23 45 67", "+37491234567"). We normalise it, so attempts count against one account.
"""
import re

from django.conf import settings

from .models import looks_like_email, normalize_phone


def client_ip(request):
    """The visitor's IP address, trusting only our own proxies (see module docstring)."""
    remote = request.META.get("REMOTE_ADDR", "")
    proxies = getattr(settings, "TRUSTED_PROXY_COUNT", 0)
    if proxies <= 0:
        return remote
    forwarded = [ip.strip() for ip in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if ip.strip()]
    if len(forwarded) >= proxies:
        return forwarded[-proxies]
    return remote


def login_identifier(request, credentials):
    """The account being tried, normalised like the login backend does."""
    value = (credentials or {}).get("identifier") or (credentials or {}).get("username")
    if value is None:
        value = request.POST.get("identifier") or request.POST.get("username") or ""
    value = value.strip()
    if not value:
        return None
    if looks_like_email(value):
        return value.lower()
    if re.fullmatch(r"[\d\s+\-().]+", value):  # a phone number, however it was typed
        return normalize_phone(value)
    return value  # an internal admin username
