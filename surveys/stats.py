"""Totals of the registration questionnaire, for the team dashboard. Counts women, never answers."""
from accounts.models import User

from .models import Survey, SurveyQuestion, SurveyResponse


def _pct(part, whole):
    return round(100 * part / whole) if whole else 0


def learner_accounts():
    """Everyone the statistics may count: learners, without team accounts or mentors."""
    return User.objects.filter(role=User.Role.LEARNER, is_staff=False)


def registration_results():
    """How learners answered, question by question, plus main device against access to a computer.

    One response per woman: if the team ever replaces the questionnaire and someone answers twice,
    only her latest response counts. Questions are matched by their code, as in the exports. A
    question added later has fewer answers, so each one shows its own total.
    """
    latest = {}
    for r in (SurveyResponse.objects.filter(user__in=learner_accounts(), survey__kind=Survey.Kind.BASELINE)
              .order_by("created_at", "id").prefetch_related("answers__question")):
        latest[r.user_id] = r

    questions, devices = {}, {}
    for response in latest.values():
        answers = {a.question.code: a for a in response.answers.all() if a.value}
        for code, a in answers.items():
            if a.question.kind == SurveyQuestion.Kind.TEXT:
                continue  # free text is read answer by answer, not counted
            row = questions.setdefault(code, {"question": a.question, "counts": {}})
            row["counts"][a.value] = row["counts"].get(a.value, 0) + 1
        if "device_main" in answers and "computer_access" in answers:
            cell = devices.setdefault(answers["device_main"].value, {"yes": 0, "no": 0})
            cell[answers["computer_access"].value] += 1

    rows = []
    for code, row in sorted(questions.items(), key=lambda item: (item[1]["question"].order, item[0])):
        total = sum(row["counts"].values())
        rows.append({"code": code, "text": row["question"].text, "total": total, "options": [
            {"label": label, "n": row["counts"].get(value, 0), "pct": _pct(row["counts"].get(value, 0), total)}
            for value, label in row["question"].options()]})
    return {
        "n_responses": len(latest),
        "questions": rows,
        "devices": [{"label": label, "yes": devices[value]["yes"], "no": devices[value]["no"],
                     "total": sum(devices[value].values())}
                    for value, label in SurveyQuestion.Device.choices if value in devices],
    }
