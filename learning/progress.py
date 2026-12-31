"""Progress helpers shared by the learner path, certificates and the team dashboard."""
from django.db import transaction
from django.utils import timezone

from .access import lock_for, passed_quiz_ids, reaches
from .models import Activity, Attempt, Track


def record_completion(user, activity, score=0, total=0, finished_run=False):
    """Mark an activity as done for a learner, keeping their best score.

    `finished_run` counts one more attempt: the quiz and scene pages set it once per run.

    Only accepted pilot participants (and team accounts) have progress saved; for anyone else
    this returns None and the page tells her the result was practice only.
    """
    if not user.is_authenticated or not user.is_participant or not activity.is_live:
        return None  # not live = the team previewing a draft
    now = timezone.now()
    with transaction.atomic():
        Attempt.objects.get_or_create(user=user, activity=activity)
        attempt = Attempt.objects.select_for_update().get(user=user, activity=activity)
        # Compared as shares, because the team may add or remove questions between two attempts.
        if not attempt.total or score * attempt.total >= attempt.score * total:
            attempt.score, attempt.total = score, total
        attempt.completed_at = attempt.completed_at or now
        if finished_run:
            attempt.tries += 1
        if (activity.kind == Activity.Kind.QUIZ and not attempt.passed_at
                and reaches(score, total, activity.pass_percent)):
            attempt.passed_at = now
        attempt.save()
    return attempt


def record_start(user, activity):
    """Note that an accepted participant opened an activity, so her page can say "In progress"."""
    if not user.is_authenticated or not user.is_participant or not activity.is_live:
        return None
    attempt, _ = Attempt.objects.get_or_create(user=user, activity=activity)
    return attempt


def started_ids(user):
    if not user.is_authenticated:
        return set()
    return set(user.attempts.values_list("activity_id", flat=True))


def completed_ids(user):
    if not user.is_authenticated:
        return set()
    return set(user.attempts.filter(completed_at__isnull=False).values_list("activity_id", flat=True))


def certificate_activities():
    return Activity.objects.filter(
        is_published=True, counts_for_certificate=True,
        track__is_published=True, track__required_for_certificate=True,
    )


def certificate_progress(user):
    """Return (done, needed) for the certificate."""
    needed = list(certificate_activities().values_list("id", flat=True))
    done = completed_ids(user) & set(needed)
    return len(done), len(needed)


def programme_activities(user):
    """The activities that count for the certificate, in path order, with her status for each.

    This is the project lead's "Completed activities: n of 3" list. The 3 is not hard-coded:
    it is whatever the team marks as counting for the certificate in the admin.
    """
    done, started, passed = completed_ids(user), started_ids(user), passed_quiz_ids(user)
    rows = []
    for activity in (certificate_activities()
                     .select_related("track__level", "track__required_quiz__track")
                     .order_by("track__order", "track__id", "order", "id")):
        state = "done" if activity.id in done else "active" if activity.id in started else "todo"
        rows.append({"activity": activity, "state": state, "lock": lock_for(user, activity.track, passed)})
    return rows


def completion_date(user):
    """The day she finished the last activity that counts: the date printed on her certificate.

    Using the completion date (not the day she opens the certificate page) keeps the date the same
    on every reprint, as the project lead's spec asks.
    """
    last = (user.attempts.filter(activity__in=certificate_activities(), completed_at__isnull=False)
            .order_by("-completed_at").values_list("completed_at", flat=True).first())
    return timezone.localdate(last) if last else timezone.localdate()


def is_certificate_ready(user):
    done, needed = certificate_progress(user)
    return user.is_authenticated and user.is_participant and needed > 0 and done >= needed


def academy_progress(user):
    """Return (done, needed) activities for the HERworld Academy certificate.

    The team's course says the weekly quizzes and the safety quiz are for practice only, so finishing
    them is enough. The final quiz must be passed: any quiz of a level that is not open to visitors.
    """
    needed = list(_academy_activities())
    done, passed = completed_ids(user), passed_quiz_ids(user)
    return sum(1 for a in needed if a.id in (passed if _must_pass(a) else done)), len(needed)


def _must_pass(activity):
    return activity.kind == Activity.Kind.QUIZ and not (activity.level or activity.track.level).open_to_visitors


def _academy_activities():
    return Activity.objects.filter(
        is_published=True, track__is_published=True, track__counts_for_academy=True,
    ).exclude(kind=Activity.Kind.MINECRAFT).select_related("level", "track__level")


def academy_completion_date(user):
    """The day of the last activity that counted: the date printed on the certificate."""
    attempts = (user.attempts.filter(activity__in=_academy_activities(), completed_at__isnull=False)
                .select_related("activity__level", "activity__track__level"))
    dates = [(a.passed_at if _must_pass(a.activity) else None) or a.completed_at for a in attempts]
    return timezone.localdate(max(dates)) if dates else timezone.localdate()


def is_academy_ready(user):
    done, needed = academy_progress(user)
    return user.is_authenticated and user.is_participant and needed > 0 and done >= needed


def tracks_with_progress(user, step=None):
    done, passed = completed_ids(user), passed_quiz_ids(user)
    tracks = (Track.objects.filter(is_published=True)
              .select_related("level", "required_quiz__track").prefetch_related("activities"))
    if step:
        tracks = tracks.filter(step=step)
    result = []
    for track in tracks:
        acts = [a for a in track.activities.all() if a.is_published]
        n_done = sum(1 for a in acts if a.id in done)
        lock = lock_for(user, track, passed)
        # A locked topic has no "next" activity, so "Continue" never points to a closed page.
        next_act = None if lock else next((a for a in acts if a.id not in done), None)
        result.append({
            "track": track,
            "lock": lock,
            "total": len(acts),
            "done": n_done,
            "percent": round(100 * n_done / len(acts)) if acts else 0,
            "next": next_act,
            "activities": [{"activity": a, "done": a.id in done} for a in acts],
        })
    return result


def _course_activities(track):
    """What she must finish for a topic to count as completed: everything published except Minecraft
    sessions, which depend on dates and places she does not control."""
    return [a for a in track.activities.all() if a.is_published and a.kind != Activity.Kind.MINECRAFT]


def published_courses():
    """Load once and pass to learning_summary when summarising many learners."""
    return list(Track.objects.filter(is_published=True)
                .select_related("level", "required_quiz__track").prefetch_related("activities"))


def learning_summary(user, courses=None):
    """Her overall progress in numbers, for her Home and for the team's export."""
    courses = published_courses() if courses is None else courses
    done, passed = completed_ids(user), passed_quiz_ids(user)
    needed = {t.id: [a.id for a in _course_activities(t)] for t in courses}
    quizzes = {a.id for t in courses for a in _course_activities(t) if a.kind == Activity.Kind.QUIZ}
    return {
        "courses": len(courses),
        "courses_completed": sum(1 for ids in needed.values() if ids and done.issuperset(ids)),
        "courses_open": sum(1 for t in courses if lock_for(user, t, passed) is None),
        "quizzes": len(quizzes),
        "quizzes_completed": len(quizzes & done),
        "quizzes_passed": len(quizzes & passed),
    }
