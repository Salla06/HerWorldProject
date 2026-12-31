"""Who can open which topic (owner's brief, 30 Dec 2026). The only place where this is decided.

- A visitor opens topics whose level is "open without an account" and that need no quiz.
- A member also opens topics of any level, once she has passed the quiz they require, if any.
- Team accounts open everything, drafts included, so they can check a course before publishing it.

Views call `lock_for` before showing or saving anything, so typing an address does not get round a
lock; templates only use the result to explain it. Quizzes are saved for accepted pilot participants
only (decision of 20 Dec 2026), so an applicant cannot pass a required quiz yet.
"""
from .models import Activity, Track

JOIN = "join"  # she needs an account first
QUIZ = "quiz"  # she needs to pass track.required_quiz


def visible_tracks(user):
    """Topics whose address works for `user`: the published ones, and drafts for the team (preview)."""
    return Track.objects.all() if user.is_authenticated and user.is_team else Track.objects.filter(is_published=True)


def visible_activities(user):
    if user.is_authenticated and user.is_team:
        return Activity.objects.all()
    return Activity.objects.filter(is_published=True, track__is_published=True)


def passed_quiz_ids(user):
    if not user.is_authenticated:
        return set()
    attempts = (user.attempts.filter(activity__kind=Activity.Kind.QUIZ, completed_at__isnull=False)
                .select_related("activity__level", "activity__track__level"))
    # The second test covers a pass mark the team lowered after her last attempt.
    return {a.activity_id for a in attempts
            if a.passed_at or reaches(a.score, a.total, a.activity.pass_percent)}


def reaches(score, total, percent):
    return total > 0 and score * 100 >= percent * total


def lock_for(user, track, passed=None):
    """None if `user` can open `track`, otherwise JOIN or QUIZ.

    Pass `passed` (from passed_quiz_ids) when checking several topics, to query it once.
    """
    if user.is_authenticated and user.is_team:
        return None
    quiz = track.required_quiz
    # Nobody can take a quiz that is not published, so it must not keep the topic closed.
    if quiz is not None and not (quiz.is_published and quiz.track.is_published):
        quiz = None
    if not user.is_authenticated:
        return JOIN if quiz or not track.level.open_to_visitors else None
    if quiz is None or quiz.pk in (passed_quiz_ids(user) if passed is None else passed):
        return None
    return QUIZ
