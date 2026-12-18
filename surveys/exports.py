"""Anonymous CSV export of survey answers, for the team's pilot reports."""
import csv
from itertools import groupby

from django.http import HttpResponse
from django.utils import timezone


def answers_csv(responses):
    """CSV of the given SurveyResponse queryset, one block per survey, one row per response.

    Each block starts with a header: survey, pseudonymous participant id, cohort, date, then one
    column per question code (e.g. ``conf_interview``), so baseline and endline files line up.
    No name, email or phone is included. Free-text answers may still contain details a participant
    typed about herself: share the file only inside the team.
    """
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="herworld-survey-answers-{timezone.localdate()}.csv"')
    response.write("\ufeff")  # lets Excel open Armenian/Russian text correctly
    writer = csv.writer(response)
    rows = (responses.select_related("survey", "user").prefetch_related("answers", "survey__questions")
            .order_by("survey__id", "created_at"))
    for survey, group in groupby(rows, key=lambda r: r.survey):
        questions = list(survey.questions.all())
        writer.writerow(["survey", "participant_id", "cohort", "answered_on"] + [q.code for q in questions])
        for r in group:
            by_question = {a.question_id: a.value for a in r.answers.all()}
            writer.writerow([survey.slug, r.user.public_id, r.user.cohort, timezone.localdate(r.created_at)]
                            + [by_question.get(q.id, "") for q in questions])
        writer.writerow([])
    return response
