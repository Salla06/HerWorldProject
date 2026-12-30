"""Test helpers shared by the other apps' tests."""
from .models import SurveyAnswer, SurveyResponse
from .registration import registration_survey

ANSWERS = {"scale": "3", "yesno": "yes", "device": "phone", "text": ""}


def complete_registration(user, **by_code):
    """Give `user` the registration answers every learner has before she can use the site.

    `by_code` sets the answer to one question, e.g. device_main="computer". Returns `user`.
    """
    survey = registration_survey()
    response = SurveyResponse.objects.create(survey=survey, user=user)
    for q in survey.questions.all():
        SurveyAnswer.objects.create(response=response, question=q, value=by_code.get(q.code, ANSWERS[q.kind]))
    return user


def questionnaire_data(survey, **by_code):
    """The same answers as form data, for posting to the questionnaire page."""
    return {f"q{q.id}": by_code.get(q.code, ANSWERS[q.kind]) for q in survey.questions.all()}
