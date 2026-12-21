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

from accounts.decorators import members_only
from accounts.models import User
from certificates.models import Certificate
from guides.models import Guide
from learning.models import Activity, MinecraftSession, Track
from learning.progress import completed_ids, is_certificate_ready
from mentoring.models import MentorRequest, Referral
from surveys.models import Survey, SurveyAnswer, SurveyQuestion

from .models import Feedback, Resource, TeamMember, Vacancy

# Targets from the HERworld pilot plan (deck, page 4)
TARGETS = {"participants": 30, "completion": 90, "referrals": 15, "satisfaction": 75}


def home(request):
    """Welcome page for visitors. Learners have their own Home (My path), so they are sent there."""
    if request.user.is_authenticated:
        return redirect("learning:path")
    return render(request, "core/home.html", {
        # Counts shown on the topic cards ("4 activities · 25 min"); only published activities count.
        "tracks": Track.objects.filter(is_published=True).annotate(
            n_activities=Count("activities", filter=Q(activities__is_published=True)),
            n_minutes=Sum("activities__minutes", filter=Q(activities__is_published=True)),
        )[:6],
        "guides": Guide.objects.filter(is_published=True)[:3],
    })


def about(request):
    return render(request, "core/about.html")


def team(request):
    return render(request, "core/team.html", {"members": TeamMember.objects.all()})


def connect(request):
    """"Connect with HERworld" (project lead's Community page): three pre-written Instagram messages.

    Public on purpose: it is how a woman asks about the next group, and how volunteers and partners
    reach the team. The site stores nothing here; she copies the text and sends it herself.
    """
    return render(request, "core/connect.html")


@members_only
def community(request):
    groups = {}
    for r in Resource.objects.filter(is_published=True):
        groups.setdefault(r.get_category_display(), []).append(r)
    return render(request, "core/community.html", {"groups": groups})


@members_only
def vacancies(request):
    today = timezone.localdate()
    items = Vacancy.objects.filter(is_published=True).filter(Q(closes_on__isnull=True) | Q(closes_on__gte=today))
    return render(request, "core/vacancies.html", {"vacancies": items})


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


def feedback(request):
    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not form.cleaned_data.get("website"):
            fb = form.save(commit=False)
            fb.page = request.META.get("HTTP_REFERER", "")[:200]
            fb.save()
        messages.success(request, _("Thank you! The team reads every message."))
        return redirect("core:feedback")
    return render(request, "core/feedback.html", {"form": form})


@require_GET
def robots_txt(request):
    lines = ["User-agent: *", "Disallow: /admin/", "Disallow: /*/my-path/", "Disallow: /*/account/",
             "Disallow: /team/", f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}"]
    return HttpResponse("\n".join(lines), content_type="text/plain")


# --- Team dashboard -------------------------------------------------------

def _pct(part, whole):
    return round(100 * part / whole) if whole else 0


def _survey_means(kind):
    """Average score per question code for one survey type, e.g. baseline confidence."""
    rows = (SurveyAnswer.objects
            .filter(response__survey__kind=kind, question__kind=SurveyQuestion.Kind.SCALE)
            .exclude(value="").select_related("question"))
    by_code = {}
    for a in rows:
        n = a.numeric()
        if n is not None:
            by_code.setdefault(a.question.code, {"text": a.question.text, "values": []})["values"].append(n)
    return {c: {"text": d["text"], "mean": round(mean(d["values"]), 2), "n": len(d["values"])}
            for c, d in by_code.items()}


def pilot_metrics():
    learners = User.objects.filter(role=User.Role.LEARNER)
    # A learner counts as enrolled once the team has accepted her pilot application (which is
    # only possible after she confirmed her email). Pending and waitlisted applicants are not
    # part of the pilot group, so they are left out of the completion rate.
    applicants = learners.filter(email_verified_at__isnull=False)
    verified = applicants.filter(application_status=User.Application.ACCEPTED)
    n_verified = verified.count()
    completed = sum(1 for u in verified if is_certificate_ready(u))
    started = learners.filter(attempts__completed_at__isnull=False).distinct().count()

    referrals = Referral.objects.all()
    sat = (SurveyAnswer.objects.filter(response__survey__kind=Survey.Kind.SATISFACTION,
                                       question__kind=SurveyQuestion.Kind.SCALE).exclude(value=""))
    sat_values = [a.numeric() for a in sat.select_related("question") if a.numeric() is not None]
    satisfied = _pct(sum(1 for v in sat_values if v >= 4), len(sat_values))

    base, end = _survey_means(Survey.Kind.BASELINE), _survey_means(Survey.Kind.ENDLINE)
    confidence = [{"code": c, "text": base[c]["text"], "baseline": base[c]["mean"], "n_base": base[c]["n"],
                   "endline": end.get(c, {}).get("mean"), "n_end": end.get(c, {}).get("n", 0)}
                  for c in base]

    activities = (Activity.objects.filter(is_published=True)
                  .annotate(n_done=Count("attempts", filter=Q(attempts__completed_at__isnull=False)))
                  .select_related("track"))
    return {
        "targets": TARGETS,
        "n_learners": learners.count(),
        "n_verified": n_verified,
        "n_unverified": learners.filter(email_verified_at__isnull=True).count(),
        "n_pending": applicants.filter(application_status=User.Application.PENDING).count(),
        "n_waitlisted": applicants.filter(application_status=User.Application.WAITLISTED).count(),
        "n_started": started,
        "n_completed": completed,
        "completion_pct": _pct(completed, n_verified),
        "n_certificates": Certificate.objects.filter(is_revoked=False).count(),
        "n_referrals": referrals.count(),
        "referral_outcomes": referrals.values("outcome").annotate(n=Count("id")).order_by("-n"),
        "n_interviews": referrals.filter(outcome=Referral.Outcome.INTERVIEW).count(),
        "n_hired": referrals.filter(outcome=Referral.Outcome.HIRED).count(),
        "satisfaction_pct": satisfied,
        "n_satisfaction_answers": len(sat_values),
        "confidence": confidence,
        "mentor": MentorRequest.objects.values("status").annotate(n=Count("id")),
        "n_mentor_new": MentorRequest.objects.filter(status=MentorRequest.Status.NEW).count(),
        "minecraft_attendance": MinecraftSession.objects.aggregate(n=Count("attended"))["n"],
        "activities": activities,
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
    m["unverified_users"] = (User.objects.filter(role=User.Role.LEARNER, email_verified_at__isnull=True)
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
                     "activities_completed", "certificate", "mentor_requests", "referrals",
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

    for u in User.objects.filter(role=User.Role.LEARNER).order_by("date_joined"):
        refs = u.referrals.all()
        writer.writerow([
            u.public_id, u.cohort, ";".join(u.goal_list), u.preferred_language, int(u.is_email_verified), u.date_joined.date(),
            len(completed_ids(u)), int(u.certificates.filter(is_revoked=False).exists()),
            u.mentor_requests.count(), refs.count(),
            int(refs.filter(outcome__in=["interview", "hired"]).exists()),
            int(refs.filter(outcome="hired").exists()),
            u.minecraft_attendance.count(),
            survey_mean(u, surveys["baseline"]), survey_mean(u, surveys["endline"]),
            survey_mean(u, surveys["satisfaction"]),
        ])
    return response
