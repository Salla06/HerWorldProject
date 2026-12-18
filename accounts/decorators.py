"""Access decorators shared by the public apps."""
from functools import wraps
from urllib.parse import urlencode

from django.shortcuts import redirect
from django.urls import reverse


def members_only(view):
    """Let only signed-in people see the page; send visitors to sign up first.

    The owner decided on 18 Dec 2026 that lessons, quizzes, practice scenarios, paperwork guides,
    help near you and jobs are for registered learners only. Visitors see the home page, About,
    the topic overview and the account pages.

    Visitors go to the sign-up page rather than the login page, because most of them do not have
    an account yet. `next` brings them back to the page they wanted after joining or logging in
    (both views check it with url_has_allowed_host_and_scheme, so it cannot point off-site).
    """
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            query = urlencode({"next": request.get_full_path()})
            return redirect(f"{reverse('accounts:register')}?{query}")
        return view(request, *args, **kwargs)
    return wrapper
