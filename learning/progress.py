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


# --- The certificate: one finished course in each of the four areas (owner's decision, 31 Dec 2026) ---

def _course_finished_at(track, attempts, passed):
    """When she finished this course, or None: every lesson and scene done and every quiz passed.

    A topic with lessons only never counts, because nothing in it shows what she learned. Minecraft
    sessions are left out: they depend on dates and places she does not control.
    """
    activities = _course_activities(track)
    if not _can_count(activities):
        return None
    dates = []
    for activity in activities:
        attempt = attempts.get(activity.id)
        if not attempt or not attempt.completed_at:
            return None
        if activity.kind == Activity.Kind.QUIZ:
            if activity.id not in passed:
                return None
            dates.append(attempt.passed_at or attempt.completed_at)
        else:
            dates.append(attempt.completed_at)
    return max(dates)


def _steps_done(track, attempts):
    """(steps done, steps in the course). A step is a lesson, a set of scenes or a quiz; a quiz counts once she
    has taken it to the end, passed or not, because a woman who does not pass may need the consultation most."""
    activities = _course_activities(track)
    done = sum(1 for a in activities if a.id in attempts and attempts[a.id].completed_at)
    return done, len(activities)


def _can_count(activities):
    return any(a.kind in (Activity.Kind.QUIZ, Activity.Kind.SCENARIO) for a in activities)


def area_progress(user):
    """The four areas in order: {"category", "name", "done", "course", "finished_at", "halfway", "courses"}.

    `course` is the course that finished the area (the earliest one) and `courses` the published ones
    she can choose from, each with its lock and steps. `halfway` = at least half of the steps of one course
    are done, which is what the consultation asks for. A finished course still counts after the team unpublishes
    it, for example when a better one replaces it. All four areas are always asked for, so the team
    keeps at least one course with a quiz or scenes published in each.
    """
    attempts = {a.activity_id: a for a in user.attempts.all()} if user.is_authenticated else {}
    passed = passed_quiz_ids(user)
    rows = {value: {"category": value, "name": label, "done": False, "course": None, "finished_at": None,
                    "halfway": False, "courses": []}
            for value, label in Track.Category.choices}
    for track in Track.objects.select_related("level", "required_quiz__track").prefetch_related("activities"):
        row = rows.get(track.category)
        if row is None:
            continue
        if not _can_count(_course_activities(track)):
            continue
        steps_done, steps = _steps_done(track, attempts)
        row["halfway"] = row["halfway"] or 2 * steps_done >= steps
        if track.is_published:
            row["courses"].append({"track": track, "lock": lock_for(user, track, passed),
                                   "steps_done": steps_done, "steps": steps})
        finished_at = _course_finished_at(track, attempts, passed)
        if finished_at and (row["finished_at"] is None or finished_at < row["finished_at"]):
            row.update(done=True, course=track, finished_at=finished_at)
    return list(rows.values())


def certificate_progress(user, areas=None):
    """Return (areas finished, areas needed). Pass `areas` (from area_progress) to query it once."""
    areas = area_progress(user) if areas is None else areas
    return sum(1 for row in areas if row["done"]), len(areas)


def is_certificate_ready(user, areas=None):
    if not user.is_authenticated or not user.is_participant:
        return False
    done, needed = certificate_progress(user, areas)
    return done == needed


def completion_date(areas):
    """The day she finished the last area: the date printed on her certificate, the same on every reprint."""
    dates = [row["finished_at"] for row in areas if row["finished_at"]]
    return timezone.localdate(max(dates)) if dates else timezone.localdate()


# --- Asking for a consultation: half of one course in each of the four areas (owner's decision, 31 Dec 2026) ---

def is_consultation_open(user, areas=None):
    """Pass `areas` (from area_progress) to query it once."""
    if not user.is_authenticated or not user.is_participant:
        return False
    areas = area_progress(user) if areas is None else areas
    return all(row["halfway"] for row in areas)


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
        course = _course_activities(track)
        to_pass = next((a for a in course if a.kind == Activity.Kind.QUIZ and a.id not in passed), None)
        result.append({
            "track": track,
            "lock": lock,
            "total": len(acts),
            "done": n_done,
            "percent": round(100 * n_done / len(acts)) if acts else 0,
            "next": next_act,
            # Finished = the same rule as for the certificate: everything done and every quiz passed.
            "finished": bool(course) and to_pass is None and all(a.id in done for a in course),
            # Everything is done but a quiz is not passed yet: the one to take again.
            "to_pass": to_pass if not lock and next_act is None else None,
            "minutes_left": sum(a.minutes for a in course if a.id not in done),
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
