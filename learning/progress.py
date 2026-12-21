"""Progress helpers shared by the learner path, certificates and the team dashboard."""
from django.utils import timezone

from .models import Activity, Attempt, Track


def record_completion(user, activity, score=0, total=0):
    """Mark an activity as done for a learner, keeping their best score.

    Only accepted pilot participants (and team accounts) have progress saved; for anyone else
    this returns None and the page tells her the result was practice only.
    """
    if not user.is_authenticated or not user.is_participant:
        return None
    attempt, created = Attempt.objects.get_or_create(user=user, activity=activity)
    if created or score >= attempt.score or not attempt.completed_at:
        attempt.score = max(score, attempt.score)
        attempt.total = total
        attempt.completed_at = attempt.completed_at or timezone.now()
        attempt.save()
    return attempt


def record_start(user, activity):
    """Note that an accepted participant opened an activity, so her page can say "In progress"."""
    if not user.is_authenticated or not user.is_participant:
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
    done, started = completed_ids(user), started_ids(user)
    rows = []
    for activity in (certificate_activities().select_related("track")
                     .order_by("track__order", "track__id", "order", "id")):
        state = "done" if activity.id in done else "active" if activity.id in started else "todo"
        rows.append({"activity": activity, "state": state})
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


def tracks_with_progress(user, step=None):
    done = completed_ids(user)
    tracks = Track.objects.filter(is_published=True).prefetch_related("activities")
    if step:
        tracks = tracks.filter(step=step)
    result = []
    for track in tracks:
        acts = [a for a in track.activities.all() if a.is_published]
        n_done = sum(1 for a in acts if a.id in done)
        next_act = next((a for a in acts if a.id not in done), None)
        result.append({
            "track": track,
            "total": len(acts),
            "done": n_done,
            "percent": round(100 * n_done / len(acts)) if acts else 0,
            "next": next_act,
        })
    return result
