import csv
from statistics import mean

from django import forms
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_GET

from accounts.models import User
from certificates.models import Certificate
from learning.access import reaches
from learning.models import Activity, Attempt, MinecraftSession
from learning.pathways import learning_pathways
from learning.tree import growing_blossoms
from learning.progress import completed_ids, is_certificate_ready, learning_summary, published_courses
from mentoring.models import MentorRequest, Referral
from surveys.models import Survey, SurveyAnswer, SurveyQuestion
from surveys.registration import registration_survey
from surveys.stats import learner_accounts, registration_results

from .models import Feedback, TeamMember

# Targets from the HERworld pilot plan (deck, page 4)
TARGETS = {"participants": 30, "completion": 90, "referrals": 15, "satisfaction": 75}


def home(request):
    """Welcome page for visitors. Learners have their own Home (My path), so they are sent there."""
    if request.user.is_authenticated:
        return redirect("learning:path")
    return render(request, "core/home.html", {
        "pathways": learning_pathways(request.user),
        "blossoms": growing_blossoms(5),  # one per step of "How it grows"
    })


def about(request):
    """About HERworld, with the team as its last section (the separate team page was merged in, 21 Dec 2026)."""
    return render(request, "core/about.html", {"members": TeamMember.objects.all()})


def privacy(request):
    return render(request, "core/privacy.html")


class FeedbackForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        label=gettext_lazy("How useful is HERworld for you?"), required=False, coerce=int, empty_value=None,
        choices=[(i, str(i)) for i in range(1, 6)], widget=forms.RadioSelect,
    )
    website = forms.CharField(required=False, widget=forms.HiddenInput)  # spam trap: humans leave it empty

    class Meta:
        model = Feedback
        fields = ["rating", "message", "name"]
        widgets = {"message": forms.Textarea(attrs={"rows": 5})}
        labels = {"message": gettext_lazy("Your message"), "name": gettext_lazy("Your name (optional)")}


def contact(request):
    """"Contact us": the message form and the three pre-written Instagram messages on one page.

    Replaces the separate "Send us a message" and "Connect with HERworld" pages (owner's decision,
    21 Dec 2026, to keep the site small for women with little web experience; no redirects from the
    old addresses). Public on purpose: it is how a woman asks about the next group, and how
    volunteers and partners reach the team. Instagram messages are copied and sent by her; only the
    form is stored, as Feedback.
    """
    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not form.cleaned_data.get("website"):
            fb = form.save(commit=False)
            fb.page = request.META.get("HTTP_REFERER", "")[:200]
            fb.save()
        messages.success(request, _("Thank you! The team reads every message."))
        return redirect("core:contact")
    return render(request, "core/contact.html", {"form": form})


@require_GET
def robots_txt(request):
    lines = ["User-agent: *", "Disallow: /admin/", "Disallow: /*/my-path/", "Disallow: /*/account/",
             "Disallow: /team/", f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}"]
    return HttpResponse("\n".join(lines), content_type="text/plain")


# --- Team dashboard -------------------------------------------------------

def _pct(part, whole):
    return round(100 * part / whole) if whole else 0


def _scale_answers(kind, learners):
    """{question code: {"text", "by_user": {user id: score}}} for one survey type, 1-5 questions only."""
    rows = (SurveyAnswer.objects
            .filter(response__survey__kind=kind, response__user__in=learners,
                    question__kind=SurveyQuestion.Kind.SCALE)
            .exclude(value="").select_related("question", "response").order_by("response__created_at"))
    by_code = {}
    for a in rows:
        n = a.numeric()
        if n is not None:
            # Keyed by user: a second response from the same woman replaces the first, never adds up.
            by_code.setdefault(a.question.code, {"text": a.question.text, "by_user": {}})["by_user"][
                a.response.user_id] = n
    return by_code


def _confidence(learners):
    """Start against end of the programme, for the pilot group.

    `change` compares the same women only (those who answered both times). The two averages cover
    whoever answered each time, so their difference alone could just reflect who left.
    """
    base = _scale_answers(Survey.Kind.BASELINE, learners)
    end = _scale_answers(Survey.Kind.ENDLINE, learners)
    rows = []
    for code, data in base.items():
        start, finish = data["by_user"], end.get(code, {}).get("by_user", {})
        both = start.keys() & finish.keys()
        rows.append({
            "code": code, "text": data["text"],
            "baseline": round(mean(start.values()), 2), "n_base": len(start),
            "endline": round(mean(finish.values()), 2) if finish else None, "n_end": len(finish),
            "change": round(mean(finish[u] - start[u] for u in both), 2) if both else None, "n_both": len(both),
        })
    return rows


def _satisfied(learners):
    """(satisfied women, women who answered). Satisfied = her own average is 4 or more out of 5."""
    scores = {}
    for data in _scale_answers(Survey.Kind.SATISFACTION, learners).values():
        for user_id, n in data["by_user"].items():
            scores.setdefault(user_id, []).append(n)
    return sum(1 for values in scores.values() if mean(values) >= 4), len(scores)


def _quiz_rows(attempts):
    """One row per published quiz, from the saved attempts of learners."""
    rows = []
    for quiz in (Activity.objects.filter(is_published=True, track__is_published=True, kind=Activity.Kind.QUIZ)
                 .select_related("track__level", "level")):
        done = [a for a in attempts if a.activity_id == quiz.id and a.completed_at]
        scored = [a for a in done if a.total]
        rows.append({
            "quiz": quiz, "level": quiz.level or quiz.track.level, "n_done": len(done),
            "n_passed": sum(1 for a in done if a.passed_at or reaches(a.score, a.total, quiz.pass_percent)),
            "mean_score": round(mean(100 * a.score / a.total for a in scored)) if scored else None,
            "mean_tries": round(mean(a.tries for a in scored), 1) if scored else None,
        })
    return rows


def pilot_metrics():
    # Team accounts can try every activity and survey, so they are left out of every figure.
    learners = learner_accounts()
    # A learner counts as enrolled once the team has accepted her pilot application (which is
    # only possible after she confirmed her email). Pending and waitlisted applicants are not
    # part of the pilot group, so they are left out of the completion rate.
    applicants = learners.filter(email_verified_at__isnull=False)
    verified = applicants.filter(application_status=User.Application.ACCEPTED)
    n_verified = verified.count()
    completed = sum(1 for u in verified if is_certificate_ready(u))
    started = verified.filter(attempts__isnull=False).distinct().count()

    referrals = Referral.objects.all()
    n_satisfied, n_satisfaction = _satisfied(verified)
    pending = applicants.filter(application_status=User.Application.PENDING)
    n_unanswered = (pending.exclude(survey_responses__survey__kind=Survey.Kind.BASELINE).count()
                    if registration_survey() else 0)

    attempts = list(Attempt.objects.filter(user__in=verified))
    activities = (Activity.objects.filter(is_published=True, track__is_published=True)
                  .annotate(n_done=Count("attempts", filter=Q(attempts__completed_at__isnull=False,
                                                              attempts__user__in=verified), distinct=True))
                  .select_related("track"))
    return {
        "targets": TARGETS,
        "n_learners": learners.count(),
        "n_verified": n_verified,
        "n_unverified": learners.filter(email_verified_at__isnull=True).count(),
        "n_unanswered": n_unanswered,
        "n_pending": pending.count() - n_unanswered,
        "n_waitlisted": applicants.filter(application_status=User.Application.WAITLISTED).count(),
        "n_started": started,
        "n_completed": completed,
        "completion_pct": _pct(completed, n_verified),
        "n_certificates": Certificate.objects.filter(is_revoked=False, user__in=learners)
                                             .values("user").distinct().count(),
        "n_referrals": referrals.count(),
        "referral_outcomes": referrals.values("outcome").annotate(n=Count("id")).order_by("-n"),
        "n_interviews": referrals.filter(outcome=Referral.Outcome.INTERVIEW).count(),
        "n_hired": referrals.filter(outcome=Referral.Outcome.HIRED).count(),
        "satisfaction_pct": _pct(n_satisfied, n_satisfaction),
        "n_satisfaction": n_satisfaction,
        "confidence": _confidence(verified),
        "mentor": MentorRequest.objects.values("status").annotate(n=Count("id")),
        "n_mentor_new": MentorRequest.objects.filter(status=MentorRequest.Status.NEW).count(),
        "minecraft_attendance": MinecraftSession.objects.aggregate(
            n=Count("attended", filter=Q(attended__in=learners)))["n"],
        "activities": activities,
        "quizzes": _quiz_rows(attempts),
        "n_feedback_open": Feedback.objects.filter(is_handled=False).count(),
    }


@staff_member_required
def team_dashboard(request):
    m = pilot_metrics()
    outcome_labels = dict(Referral.Outcome.choices)
    for row in m["referral_outcomes"]:
        row["label"] = outcome_labels.get(row["outcome"], row["outcome"])
    status_labels = dict(MentorRequest.Status.choices)
    m["mentor"] = [{"label": status_labels.get(r["status"]), "n": r["n"]} for r in m["mentor"]]
    # Questionnaire answers have their own permission: content editors open this page but may not see them.
    if request.user.has_perm("surveys.view_surveyresponse"):
        m["registration"] = registration_results()
    m["unverified_users"] = (learner_accounts().filter(email_verified_at__isnull=True)
                             .order_by("date_joined")[:10])
    return render(request, "core/team_dashboard.html", m)


@staff_member_required
def export_csv(request):
    """One anonymous row per learner, for the pilot report. No names, emails or phones."""
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="herworld-pilot-{timezone.localdate()}.csv"'
    response.write("﻿")  # lets Excel open Armenian/Russian text correctly
    writer = csv.writer(response)
    surveys = {k: Survey.Kind[k.upper()] for k in ("baseline", "endline", "satisfaction")}
    writer.writerow(["participant_id", "cohort", "goals", "language", "email_confirmed", "joined",
                     "activities_completed", "topics_completed", "topics_open", "quizzes_completed",
                     "quizzes_passed", "quiz_attempts", "certificate", "academy_certificate", "mentor_requests", "referrals",
                     "got_interview", "got_job_or_started", "minecraft_sessions_attended",
                     "baseline_mean", "endline_mean", "satisfaction_mean"])

    def survey_mean(user, kind):
        # Only 1–5 scale questions, as on the dashboard: yes/no answers (stored as 0/1) would
        # drag the average down and make baseline and endline incomparable.
        vals = [a.numeric() for a in SurveyAnswer.objects.filter(
            response__user=user, response__survey__kind=kind,
            question__kind=SurveyQuestion.Kind.SCALE).select_related("question")]
        vals = [v for v in vals if v is not None]
        return round(mean(vals), 2) if vals else ""

    courses = published_courses()
    for u in learner_accounts().order_by("date_joined"):
        refs = u.referrals.all()
        learning = learning_summary(u, courses)
        tries = u.attempts.filter(activity__kind=Activity.Kind.QUIZ).aggregate(n=Sum("tries"))["n"] or 0
        writer.writerow([
            u.public_id, u.cohort, ";".join(u.goal_list), u.preferred_language, int(u.is_email_verified), u.date_joined.date(),
            len(completed_ids(u)), learning["courses_completed"], learning["courses_open"],
            learning["quizzes_completed"], learning["quizzes_passed"], tries, *[int(u.certificates.filter(is_revoked=False, kind=kind).exists())
              for kind in (Certificate.Kind.PATHWAY, Certificate.Kind.ACADEMY)],
            u.mentor_requests.count(), refs.count(),
            int(refs.filter(outcome__in=["interview", "hired"]).exists()),
            int(refs.filter(outcome="hired").exists()),
            u.minecraft_attendance.count(),
            survey_mean(u, surveys["baseline"]), survey_mean(u, surveys["endline"]),
            survey_mean(u, surveys["satisfaction"]),
        ])
    return response
