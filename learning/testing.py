"""Helpers for tests only."""
from datetime import timedelta

from django.utils import timezone

from .models import Activity, Attempt, Track

# One short course of the starter content for each area.
COURSES = {"practical": "life-in-armenia", "social": "a-day-in-herworld", "economic": "job-interview",
           "empowerment": "womens-rights"}


def finish_course(user, slug, when=None, right=10):
    """Every lesson, scene and quiz of a topic, except Minecraft, with `right` answers of 10 in the quizzes."""
    when = when or timezone.now()
    for activity in Track.objects.get(slug=slug).activities.exclude(kind=Activity.Kind.MINECRAFT):
        quiz = activity.kind == Activity.Kind.QUIZ
        passed = quiz and right * 10 >= activity.pass_percent
        Attempt.objects.update_or_create(user=user, activity=activity, defaults={
            "completed_at": when, "score": right if quiz else 0, "total": 10 if quiz else 0,
            "passed_at": when if passed else None})


def finish_half_a_course(user, slug):
    """The first half of a topic's steps, rounded up, in path order."""
    steps = list(Track.objects.get(slug=slug).activities.exclude(kind=Activity.Kind.MINECRAFT))
    for activity in steps[:(len(steps) + 1) // 2]:
        Attempt.objects.update_or_create(user=user, activity=activity, defaults={"completed_at": timezone.now()})


def finish_one_course_per_area(user, first_day=None):
    """One course a day, so the last area is finished three days after `first_day`."""
    for day, slug in enumerate(COURSES.values()):
        finish_course(user, slug, first_day + timedelta(days=day) if first_day else None)
