"""The registration questionnaire: the last, compulsory step of creating an account.

It is the active survey of type Baseline (owner's brief, 30 Dec 2026; before that it was an optional
card shown to accepted participants). The check runs on every page of the site, in
RegistrationQuestionnaireMiddleware, and not in the sign-up view, so that every way into an account
(emailed code, password reset, an account made by the team, an older account) leads to it.
"""
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import urlencode

from .models import Survey, SurveyResponse


def registration_survey():
    return (Survey.objects.filter(kind=Survey.Kind.BASELINE, is_active=True, questions__isnull=False)
            .order_by("id").distinct().first())


def has_answered(user):
    # Any baseline survey counts, so replacing the questionnaire does not question everyone again.
    return SurveyResponse.objects.filter(user=user, survey__kind=Survey.Kind.BASELINE).exists()


def questionnaire_to_fill(user):
    """The survey a signed-in learner still has to answer, or None (team and mentors are exempt)."""
    if not user.is_authenticated or user.is_team or user.role != user.Role.LEARNER or has_answered(user):
        return None
    return registration_survey()


class RegistrationQuestionnaireMiddleware:
    """Until she has answered, every page of the site leads a learner to the questionnaire.

    A new page is covered without doing anything. OPEN lists what must stay reachable: leaving,
    reading the privacy notice, asking for help, and her rights over her own data.
    """

    OPEN = {"accounts:logout", "accounts:my_data", "accounts:delete", "core:privacy", "core:contact"}
    # Django's own addresses (language switch, sitemap, uploaded files) have no namespace. The team
    # area checks permissions itself.
    OTHER_NAMESPACES = {"", "admin", "team"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        if match.namespace in self.OTHER_NAMESPACES or match.view_name in self.OPEN:
            return None
        survey = questionnaire_to_fill(request.user)
        if survey is None or (match.view_name == "surveys:take" and view_kwargs.get("slug") == survey.slug):
            return None
        url = reverse("surveys:take", args=[survey.slug])
        if request.method == "GET":  # bring her back to the page she wanted
            url += "?" + urlencode({"next": request.get_full_path()})
        return redirect(url)
