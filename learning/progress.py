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
