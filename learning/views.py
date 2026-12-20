from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from accounts.decorators import members_only
from mentoring.models import MentorRequest, Referral
from surveys.models import Survey

from .models import Activity, Attempt, Choice, MinecraftSession, Track
from .progress import (certificate_progress, completed_ids, is_certificate_ready, record_completion,
                       tracks_with_progress)


def track_list(request):
    """Public overview of the topics. Visitors see titles and summaries only; opening a topic needs an account."""
    return render(request, "learning/track_list.html", {
        "learn_tracks": tracks_with_progress(request.user, Track.Step.LEARN),
        "practise_tracks": tracks_with_progress(request.user, Track.Step.PRACTISE),
    })


@members_only
def track_detail(request, slug):
    track = get_object_or_404(Track, slug=slug, is_published=True)
    done = completed_ids(request.user)
    activities = [{"activity": a, "done": a.id in done} for a in track.published_activities()]
    return render(request, "learning/track_detail.html", {"track": track, "activities": activities})


@login_required
def path(request):
    """The learner's home: the 5-step HERworld pathway."""
    user = request.user
    # The pilot questionnaires measure the pilot group only, so they are offered once she is accepted.
    baseline = (Survey.objects.filter(kind=Survey.Kind.BASELINE, is_active=True).first()
                if user.is_participant else None)
    baseline_done = bool(baseline and baseline.responses.filter(user=user).exists())
    learn = tracks_with_progress(user, Track.Step.LEARN)
    practise = tracks_with_progress(user, Track.Step.PRACTISE)

    def state(tracks):
        total = sum(t["total"] for t in tracks)
        done = sum(t["done"] for t in tracks)
        return "done" if total and done >= total else ("active" if done else "todo")

    mentor_req = MentorRequest.objects.filter(user=user).order_by("-created_at").first()
    referrals = Referral.objects.filter(user=user).count()
    cert_done, cert_needed = certificate_progress(user)
    steps = [
        {"n": 1, "icon": "path", "title": _("Set your goal"), "text": _("Tell us what you want to achieve and answer a short starting questionnaire."),
         "state": "done" if (user.goal and (baseline_done or not baseline)) else "active"},
        {"n": 2, "icon": "learn", "title": _("Learn"), "text": _("Short lessons you can do in 5–10 minutes, at any time."),
         "state": state(learn)},
        {"n": 3, "icon": "practise", "title": _("Practise"), "text": _("Everyday scenarios on the website and in Minecraft Education."),
         "state": state(practise)},
        {"n": 4, "icon": "connect", "title": _("Meet a mentor"), "text": _("One-to-one help with your CV, documents and next steps."),
         "state": ("done" if mentor_req and mentor_req.status == MentorRequest.Status.DONE
                   else "active" if mentor_req else "todo")},
        {"n": 5, "icon": "thrive", "title": _("Take the next step"), "text": _("Introductions to employers, services and training."),
         "state": "done" if referrals else "todo"},
    ]
    # "Continue where you left off": the first unfinished track the learner has started,
    # otherwise the first unfinished track in path order (learn tracks before practice).
    unfinished = [t for t in learn + practise if t["next"]]
    resume = next((t for t in unfinished if t["done"]), unfinished[0] if unfinished else None)
    upcoming = (MinecraftSession.objects.filter(registered=user, starts_at__gte=timezone.now())
                .select_related("activity")[:3])
    pending_surveys = (Survey.objects.filter(is_active=True, open_to_learners=True).exclude(responses__user=user)
                       if user.is_participant else Survey.objects.none())
    return render(request, "learning/path.html", {
        "steps": steps,
        "resume": resume,
        "learn_tracks": learn,
        "practise_tracks": practise,
        "baseline": baseline if not baseline_done else None,
        "mentor_request": mentor_req,
        "cert_done": cert_done,
        "cert_needed": cert_needed,
        "cert_ready": is_certificate_ready(user),
        "upcoming_sessions": upcoming,
        "pending_surveys": pending_surveys,
    })


@members_only
def activity_detail(request, slug):
    activity = get_object_or_404(Activity, slug=slug, is_published=True, track__is_published=True)
    if activity.has_questions:
        return _question_flow(request, activity)
    context = {"activity": activity, "done": activity.id in completed_ids(request.user),
               "next_activity": activity.next_activity()}
    if activity.kind == Activity.Kind.MINECRAFT:
        sessions = activity.sessions.filter(starts_at__gte=timezone.now())
        context["sessions"] = sessions
        if request.user.is_authenticated:
            context["my_sessions"] = set(sessions.filter(registered=request.user).values_list("id", flat=True))
        context["script"] = (activity.script or activity).questions.prefetch_related("choices")
    return _render_activity(request, "learning/activity.html", context)


@login_required
def quiz_list(request):
    """Every quiz, grouped by topic, with the learner's best score: the "Quiz" item of the learner menu."""
    attempts = {a.activity_id: a for a in Attempt.objects.filter(user=request.user)}
    topics = []
    for track in Track.objects.filter(is_published=True).prefetch_related("activities"):
        quizzes = [{"activity": a, "attempt": attempts.get(a.id),
                    "lesson": next((l for l in track.published_activities() if l.kind == Activity.Kind.LESSON
                                    and l.order <= a.order), None)}
                   for a in track.published_activities().filter(kind=Activity.Kind.QUIZ)]
        if quizzes:
            topics.append({"track": track, "quizzes": quizzes})
    return render(request, "learning/quiz_list.html", {"topics": topics})


@login_required
@require_POST
def mark_done(request, slug):
    activity = get_object_or_404(Activity, slug=slug, kind=Activity.Kind.LESSON)
    nxt = activity.next_activity()
    if record_completion(request.user, activity):
        messages.success(request, _("Well done! Lesson completed."))
    else:
        messages.info(request, _("Well done! This was practice, so it is not saved in your account."))
    return redirect(nxt.get_absolute_url() if nxt else activity.track.get_absolute_url())


@login_required
@require_POST
def register_session(request, pk):
    session = get_object_or_404(MinecraftSession, pk=pk, starts_at__gte=timezone.now())
    if not request.user.is_participant:
        # Places are for the pilot group; the join instructions are only shown to booked people.
        messages.info(request, _("Minecraft sessions are for women in the pilot group."))
    elif session.registered.filter(pk=request.user.pk).exists():
        session.registered.remove(request.user)
        messages.info(request, _("You are no longer registered for this session."))
    elif session.places_left > 0:
        session.registered.add(request.user)
        messages.success(request, _("You are registered! The joining instructions are below."))
    else:
        messages.error(request, _("Sorry, this session is full."))
    return redirect(session.activity.get_absolute_url())


def _render_activity(request, template, context):
    """Render an activity page with its topic outline (sidebar and "Step 2 of 5" progress).

    Called at render time, after any completion was recorded, so the outline is up to date.
    """
    activity = context["activity"]
    done = completed_ids(request.user)
    acts = list(activity.track.published_activities())
    position = next((i for i, a in enumerate(acts, 1) if a.id == activity.id), 1)
    context.update({
        "outline": [{"activity": a, "done": a.id in done, "current": a.id == activity.id} for a in acts],
        "position": position,
        "count": len(acts),
        "track_percent": round(100 * position / len(acts)) if acts else 0,
        # After a "learn" topic, point to the first practice topic (the practice world card).
        "practise_track": (Track.objects.filter(is_published=True, step=Track.Step.PRACTISE).first()
                           if activity.track.step == Track.Step.LEARN else None),
    })
    return render(request, template, context)


def _question_flow(request, activity):
    """One question per screen. The first answer to each question is what counts in the score."""
    questions = list(activity.questions.prefetch_related("choices"))
    key = f"activity-{activity.id}"
    state = request.session.get(key, {"first": {}})
    total = len(questions)
    context = {"activity": activity, "total": total}

    if request.GET.get("done") and total:
        score = sum(1 for v in state["first"].values() if v)
        answered = len(state["first"])
        saved = bool(answered >= total and record_completion(request.user, activity, score, total))
        context.update({"finished": True, "saved": saved, "score": score, "answered": answered,
                        "next_activity": activity.next_activity()})
        return _render_activity(request, "learning/question.html", context)

    try:
        n = int(request.GET.get("q") or request.POST.get("q") or 0)
    except ValueError:
        n = 0
    if n < 1 or n > total:
        if request.GET.get("restart"):
            state = {"first": {}}
            request.session[key] = state
        context.update({"intro": True, "done": activity.id in completed_ids(request.user)})
        return _render_activity(request, "learning/question.html", context)

    if n == 1 and request.GET.get("restart"):
        state = {"first": {}}
        request.session[key] = state

    question = questions[n - 1]
    context.update({"question": question, "n": n, "is_last": n == total,
                    "progress": round(100 * (n - 1) / total)})
    if request.method == "POST":
        choice = Choice.objects.filter(pk=request.POST.get("choice"), question=question).first()
        if choice:
            state["first"].setdefault(str(question.id), choice.is_correct)
            request.session[key] = state
            context["chosen"] = choice
            context["progress"] = round(100 * n / total)
    return _render_activity(request, "learning/question.html", context)
