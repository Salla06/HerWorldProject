"""Helpers for django-axes (login lockout), and the check on "take me back to this page" addresses.

Two things matter for a fair lockout on HERworld:

1. **Which IP address is the visitor's.** In production the site runs behind Render's proxy,
   so `REMOTE_ADDR` is the proxy's address and is the same for every visitor. Using it would
   let six wrong passwords from anyone lock everyone out. The real address is the one the
   trusted proxy appended to `X-Forwarded-For`. We count `TRUSTED_PROXY_COUNT` entries from the
   right of that header; anything further left was written by the client and can be forged.

2. **Which account is being tried.** Emails are lower-cased, like the login backend does,
   so "Ani@Mail.com" and "ani@mail.com" count against one account.
"""
from django.conf import settings
from django.utils.http import url_has_allowed_host_and_scheme

from .models import looks_like_email


def safe_next(request):
    """The page to go back to after a form (`next`), or None if it is missing or points off-site."""
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(next_url, {request.get_host()}):
        return next_url
    return None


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
    return value  # an internal admin username
