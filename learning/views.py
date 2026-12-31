from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from accounts.decorators import members_only
from mentoring.models import MentorRequest
from surveys.models import Survey

from .access import lock_for, passed_quiz_ids, visible_activities, visible_tracks
from .models import Activity, Choice, MinecraftSession, Track
from .pathways import areas_with_courses, learning_pathways
from .pictures import PLACES, course_picture
from .progress import (area_progress, certificate_progress, completed_ids, is_certificate_ready, learning_summary,
                       record_completion, record_start, tracks_with_progress)
from .town import CERTIFICATE, SEEN_KEY, build


def track_list(request):
    """Public overview of the topics, for visitors, grouped into learning pathways.

    Learners already see every topic on their Home (My path), so they are sent there, the same way
    the welcome page does (owner's decision, 21 Dec 2026: one place per thing for learners).
    """
    if request.user.is_authenticated:
        return redirect("learning:path")
    return render(request, "learning/track_list.html", {"pathways": learning_pathways(request.user)})


def track_detail(request, slug):
    """A topic and its activities. When the topic is locked for her, the same page says what opens it
    instead of listing the activities; every address inside the topic leads back here."""
    track = get_object_or_404(visible_tracks(request.user).select_related("level", "required_quiz__track"), slug=slug)
    lock = lock_for(request.user, track)
    attempts = {}
    if request.user.is_authenticated:
        attempts = {a.activity_id: a for a in request.user.attempts.filter(activity__track=track)}
    activities = []
    for a in [] if lock else track.activities_for(request.user):
        attempt = attempts.get(a.id)
        activities.append({"activity": a, "attempt": attempt, "done": bool(attempt and attempt.completed_at)})
    return render(request, "learning/track_detail.html", {"track": track, "activities": activities, "lock": lock})


def _areas(user):
    """Her four areas with their courses, and the areas as the certificate counts them."""
    counted = area_progress(user)
    rows = tracks_with_progress(user, Track.Step.LEARN) + tracks_with_progress(user, Track.Step.PRACTISE)
    return areas_with_courses(counted, rows), counted, rows


@login_required
def path(request):
    """The learner's Home: a street with a house for each area and one for the certificate, then the four areas,
    what is left for the certificate, mentor and sessions.

    The "Your 5 steps" explainer was removed on 21 Dec 2026 (owner's decision): it repeated in words
    what the progress list and topic cards already show.
    """
    user = request.user
    areas, counted, rows = _areas(user)
    mentor_req = MentorRequest.objects.filter(user=user).order_by("-created_at").first()
    cert_done, cert_needed = certificate_progress(user, counted)
    # "Continue where you left off": the first unfinished track the learner has started,
    # otherwise the first unfinished track in path order (learn tracks before practice).
    unfinished = [t for t in rows if t["next"]]
    resume = next((t for t in unfinished if t["done"]), unfinished[0] if unfinished else None)
    upcoming = (MinecraftSession.objects.filter(registered=user, starts_at__gte=timezone.now())
                .select_related("activity")[:3])
    pending_surveys = (Survey.objects.filter(is_active=True, open_to_learners=True).exclude(responses__user=user)
                       if user.is_participant else Survey.objects.none())
    # The street remembers what she saw last time, so that new lights and newly opened courses show once.
    seen = request.session.get(SEEN_KEY)
    certificate_house, opened, now = build(areas, seen)
    # She stands at the house of a course that has just opened, otherwise of the one to continue with,
    # then of one whose quiz is still to pass, and at the
    # certificate once everything is finished.
    lead = opened[0] if opened else resume or next((row for row in rows if row["to_pass"]), None)
    now["at"] = lead["track"].category if lead else CERTIFICATE
    if now != seen:
        request.session[SEEN_KEY] = now
    return render(request, "learning/path.html", {
        "areas": areas,
        "counted": counted,
        "summary": learning_summary(user),
        "courses_finished": sum(row["finished"] for row in rows),
        "courses_total": len(rows),
        "resume": resume,
        "opened": opened,
        "lead": lead,
        "here": now["at"],
        "came_from": seen["at"] if seen else "",
        "certificate_house": certificate_house,
        "practise_tracks": [row for row in rows if row["track"].step == Track.Step.PRACTISE],
        "mentor_request": mentor_req,
        "cert_done": cert_done,
        "cert_needed": cert_needed,
        "cert_ready": is_certificate_ready(user, counted),
        "upcoming_sessions": upcoming,
        "pending_surveys": pending_surveys,
    })


@login_required
def area(request, category):
    """One learning area for a learner: its landscape, what is left, and its courses. The one she is in the
    middle of comes first."""
    here = next((a for a in _areas(request.user)[0] if a["category"] == category), None)
    if here is None:
        raise Http404
    for row in here["courses"]:
        row["picture"] = course_picture(row["track"].slug)
        row["started"] = bool(row["done"]) and not row["finished"] and not row["lock"]
    here["courses"].sort(key=lambda row: not row["started"])  # stable: the others keep the team's order
    # Next time, the woman on her Home sets off from this house.
    seen = request.session.get(SEEN_KEY)
    if seen and seen["at"] != category:
        request.session[SEEN_KEY] = {**seen, "at": category}
    return render(request, "learning/area.html", {"area": here, "place": PLACES[category]})


def _open_activity(request, slug, **filters):
    """The activity, or None if its topic is locked for this person (404 if she cannot see it)."""
    activity = get_object_or_404(
        visible_activities(request.user).select_related("level", "track__level", "track__required_quiz__track"),
        slug=slug, **filters)
    return None if lock_for(request.user, activity.track) else activity


def activity_detail(request, slug):
    activity = _open_activity(request, slug)
    if activity is None:
        return redirect("learning:track", slug=Activity.objects.values_list("track__slug", flat=True).get(slug=slug))
    if not activity.is_open_to_visitors:
        return members_only(_activity_page)(request, activity)
    if activity.kind == Activity.Kind.QUIZ and activity.has_questions:
        return _quiz_flow(request, activity)
    if activity.kind == Activity.Kind.SCENARIO and activity.has_questions:
        return _scene_flow(request, activity)
    return _activity_page(request, activity)


def _activity_page(request, activity):
    context = {"activity": activity, "done": activity.id in completed_ids(request.user),
               "next_activity": activity.next_activity(request.user)}
    if activity.kind == Activity.Kind.MINECRAFT:
        sessions = activity.sessions.filter(starts_at__gte=timezone.now())
        context["sessions"] = sessions
        if request.user.is_authenticated:
            context["my_sessions"] = set(sessions.filter(registered=request.user).values_list("id", flat=True))
        context["script"] = (activity.script or activity).questions.prefetch_related("choices")
    return _render_activity(request, "learning/activity.html", context)


@login_required
@require_POST
def mark_done(request, slug):
    activity = _open_activity(request, slug, kind=Activity.Kind.LESSON)
    if activity is None:
        return redirect("learning:activity", slug=slug)  # which leads to the page explaining the lock
    nxt = activity.next_activity(request.user)
    if record_completion(request.user, activity):
        messages.success(request, _("Well done! Lesson completed."))
    else:
        messages.info(request, _("Well done! This was practice, so it is not saved in your account."))
    return redirect(nxt.get_absolute_url() if nxt else activity.track.get_absolute_url())


@login_required
@require_POST
def register_session(request, pk):
    session = get_object_or_404(MinecraftSession, pk=pk, starts_at__gte=timezone.now())
    if lock_for(request.user, session.activity.track):
        return redirect(session.activity.track.get_absolute_url())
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


def _first_open_practice(user):
    tracks = Track.objects.filter(is_published=True, step=Track.Step.PRACTISE).select_related(
        "level", "required_quiz__track")
    return next((t for t in tracks if not lock_for(user, t)), None)


def _finish_run(request, activity, questions, state, key):
    """Save a finished quiz or set of scenes and return what the last screen needs.

    The page can be reloaded or reached again with the back button, so the run is marked in the
    session once it is saved: one run counts as one attempt.
    """
    score = sum(1 for q in questions if state["first"].get(str(q.id)))
    if state.get("counted"):
        saved = True
    else:
        saved = bool(record_completion(request.user, activity, score, len(questions), finished_run=True))
        if saved:
            state["counted"] = True
            request.session[key] = state
    return {"finished": True, "saved": saved, "score": score, "next_activity": activity.next_activity(request.user)}


def _unlock_context(user, activity):
    """The published topics this quiz opens, and whether she has opened them."""
    unlocks = list(activity.unlocks.filter(is_published=True))
    return {"unlocks": unlocks, "quiz_passed": bool(unlocks) and activity.id in passed_quiz_ids(user)}


def _render_activity(request, template, context):
    """Render an activity page with its topic outline (sidebar and "Step 2 of 5" progress).

    Called at render time, after any completion was recorded, so the outline is up to date.
    """
    activity = context["activity"]
    done = completed_ids(request.user)
    acts = list(activity.track.activities_for(request.user))
    position = next((i for i, a in enumerate(acts, 1) if a.id == activity.id), 1)
    context.update({
        "outline": [{"activity": a, "done": a.id in done, "current": a.id == activity.id} for a in acts],
        "position": position,
        "count": len(acts),
        "track_percent": round(100 * position / len(acts)) if acts else 0,
        # After a "learn" topic, point to the first practice topic (the practice world card).
        "practise_track": (_first_open_practice(request.user)
                           if activity.track.step == Track.Step.LEARN else None),
    })
    return render(request, template, context)


def _scene_flow(request, activity):
    """The project lead's simulation rules (HERworld_EN_HY.json, 19 Dec 2026).

    One scene per screen. She picks what she would say (buttons A-D) and the reply appears right
    under her choice. A reply marked "best answer" lets her go on; any other reply keeps every option
    open (in the lead's scenes only the ticket machine has such replies). "Try another reply" shows
    the options of this scene again and changes nothing else. As in quizzes, her place is kept in
    the session so scenes cannot be skipped, and the result is saved once, at the end, for accepted
    participants only. The first reply per scene is kept as the score for the team's monitoring.
    """
    scenes = list(activity.questions.prefetch_related("choices"))
    total = len(scenes)
    key = f"scene-{activity.id}"
    state = request.session.get(key) or {"done": [], "first": {}}
    context = {"activity": activity, "total": total, "is_participant":
               request.user.is_authenticated and request.user.is_participant,
               "minecraft": activity.track.activities_for(request.user).filter(kind=Activity.Kind.MINECRAFT).first()}

    def first_open():
        return next((i for i, q in enumerate(scenes, 1) if q.id not in state["done"]), None)

    if request.GET.get("restart"):
        state = {"done": [], "first": {}}
        request.session[key] = state
        record_start(request.user, activity)

    if request.GET.get("done"):
        if first_open():
            return redirect(f"{activity.get_absolute_url()}?s={first_open()}")
        context.update(_finish_run(request, activity, scenes, state, key))
        return _render_activity(request, "learning/scenes.html", context)

    try:
        n = int(request.GET.get("s") or 0)
    except ValueError:
        n = 0
    if n < 1 or n > total:
        context.update({"intro": True, "done": activity.id in completed_ids(request.user)})
        return _render_activity(request, "learning/scenes.html", context)
    limit = first_open() or total
    if n > limit:
        return redirect(f"{activity.get_absolute_url()}?s={limit}")

    scene = scenes[n - 1]
    passed = scene.id in state["done"]
    context.update({"scene": scene, "n": n, "is_last": n == total, "passed": passed,
                    "progress": round(100 * (n - 1 + passed) / total)})
    if request.method == "POST":
        choice = Choice.objects.filter(pk=request.POST.get("choice"), question=scene).first()
        if choice is not None:
            state["first"].setdefault(str(scene.id), choice.is_correct)
            if choice.is_correct and not passed:
                state["done"].append(scene.id)
            request.session[key] = state
            passed = scene.id in state["done"]
            # After a reply that goes on, the options lock until she asks to try another reply.
            context.update({"chosen": choice, "passed": passed, "locked": choice.is_correct,
                            "progress": round(100 * (n - 1 + passed) / total)})
    return _render_activity(request, "learning/scenes.html", context)


def _quiz_flow(request, activity):
    """The project lead's quiz rules (HERworld_EN_HY.json, 19 Dec 2026).

    One question at a time with radio buttons and a "Check answer" button. After a wrong answer
    the question stays open and she tries another answer; she moves on only after a right one,
    with unlimited tries, so finishing the quiz means every answer was found. The explanation is
    shown after either outcome. Which answer is right is only known on the server: the page never
    sends it before she checks.

    Progress inside the quiz is kept in the session (`solved`), so the address bar cannot skip a
    question. Her first try per question is also kept and saved as the score. Since 30 Dec 2026 that
    score decides whether the quiz is passed, which matters only when it opens another topic. She is
    never told that she failed: the last screen says what opens the next topic and offers a retake.
    """
    questions = list(activity.questions.prefetch_related("choices"))
    total = len(questions)
    key = f"quiz-{activity.id}"
    state = request.session.get(key) or {"solved": [], "first": {}}
    context = {"activity": activity, "total": total, "is_participant":
               request.user.is_authenticated and request.user.is_participant}
    context.update(_unlock_context(request.user, activity))

    def first_unsolved():
        return next((i for i, q in enumerate(questions, 1) if q.id not in state["solved"]), None)

    if request.GET.get("restart"):
        state = {"solved": [], "first": {}}
        request.session[key] = state
        record_start(request.user, activity)

    if request.GET.get("done"):
        if first_unsolved():
            return redirect(f"{activity.get_absolute_url()}?q={first_unsolved()}")
        context.update(_finish_run(request, activity, questions, state, key))
        context.update(_unlock_context(request.user, activity))  # this run may have opened a topic
        return _render_activity(request, "learning/quiz.html", context)

    try:
        n = int(request.GET.get("q") or 0)
    except ValueError:
        n = 0
    if n < 1 or n > total:
        context.update({"intro": True, "done": activity.id in completed_ids(request.user)})
        return _render_activity(request, "learning/quiz.html", context)
    # No skipping ahead: go to the first question she has not answered right yet.
    limit = first_unsolved() or total
    if n > limit:
        return redirect(f"{activity.get_absolute_url()}?q={limit}")

    question = questions[n - 1]
    solved = question.id in state["solved"]
    context.update({"question": question, "n": n, "is_last": n == total, "solved": solved,
                    "progress": round(100 * (n - 1 + solved) / total)})
    if request.method == "POST":
        choice = Choice.objects.filter(pk=request.POST.get("choice"), question=question).first()
        if choice is None:
            context["required"] = True
        else:
            state["first"].setdefault(str(question.id), choice.is_correct)
            if choice.is_correct and not solved:
                state["solved"].append(question.id)
            request.session[key] = state
            solved = question.id in state["solved"]
            context.update({"chosen": choice, "solved": solved,
                            "progress": round(100 * (n - 1 + solved) / total)})
    return _render_activity(request, "learning/quiz.html", context)
