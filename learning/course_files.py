"""Courses kept in a file: used by the admin's "Import courses" page and by `seed_content`.

The repository is public, so a course whose quiz answers must stay private is never added to it: the
team uploads its file in the admin instead (see docs/ARCHITECTURE.md, "Course files", for the format).
"""
import re

from django.db import transaction

from .models import Activity, Choice, Level, Question, Track

LANGUAGES = ("en", "ru", "hy")
EMPTY = dict.fromkeys(LANGUAGES, "")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class CourseFileError(Exception):
    """The file cannot be used. `problems` is a list of sentences for the team."""

    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = problems


def _fields(**kwargs):
    """title={"en": ..} -> title_en=.., other values unchanged."""
    out = {}
    for name, value in kwargs.items():
        out.update({f"{name}_{lang}": value[lang] for lang in LANGUAGES} if isinstance(value, dict) else {name: value})
    return out


def check(data):
    """Raise CourseFileError unless every course in `data` can be created. Nothing is saved here."""
    problems = []

    def text(value, where, limit=None):
        if not isinstance(value, dict) or any(not isinstance(value.get(la), str) or not value[la].strip() for la in LANGUAGES):
            problems.append(f"{where}: the text is needed in English, Russian and Armenian.")
        elif limit and any(len(value[la]) > limit for la in LANGUAGES):
            problems.append(f"{where}: longer than {limit} characters.")

    def slug(value, where, limit=50):
        if not isinstance(value, str) or not SLUG.fullmatch(value) or len(value) > limit:
            problems.append(f"{where}: the web address must be small letters, digits and hyphens ({limit} at most).")
            return
        if value in seen:
            problems.append(f"{where}: the web address “{value}” is used twice in the file.")
        seen.add(value)

    def level(code, where):
        if not isinstance(code, str) or code not in levels:
            problems.append(f"{where}: the level “{code}” does not exist (Admin → Levels).")

    courses = data.get("courses") if isinstance(data, dict) else None
    if not isinstance(courses, list) or not courses:
        raise CourseFileError(["This is not a HERworld course file."])
    levels, seen = set(Level.objects.values_list("code", flat=True)), set()
    for n, course in enumerate(courses, 1):
        where = f"Course {n}"
        if not isinstance(course, dict):
            problems.append(f"{where}: cannot be read.")
            continue
        slug(course.get("slug"), where)
        text(course.get("title"), f"{where}, title", 120)
        text(course.get("summary"), f"{where}, summary")
        level(course.get("level"), where)
        if course.get("category") not in Track.Category.values:
            problems.append(f"{where}: the learning area “{course.get('category')}” does not exist.")
        if not isinstance(course.get("order"), int) or course["order"] < 0:
            problems.append(f"{where}: the order must be a number.")
        if not isinstance(course.get("icon", ""), str) or len(course.get("icon", "")) > 8:
            problems.append(f"{where}: the icon must be one emoji.")
        activities = course.get("activities")
        if not isinstance(activities, list) or not activities:
            problems.append(f"{where}: it has no lesson or quiz.")
            continue
        for i, a in enumerate(activities, 1):
            at = f"{where}, activity {i}"
            if not isinstance(a, dict) or a.get("kind") not in (Activity.Kind.LESSON, Activity.Kind.QUIZ):
                problems.append(f"{at}: it must be a lesson or a quiz.")
                continue
            slug(a.get("slug"), at)
            text(a.get("title"), f"{at}, title", 160)
            if not isinstance(a.get("minutes"), int) or a["minutes"] < 1:
                problems.append(f"{at}: the minutes must be a number.")
            if a["kind"] == Activity.Kind.LESSON:
                text(a.get("body"), f"{at}, text")
                continue
            if a.get("level") is not None:
                level(a["level"], at)
            questions = a.get("questions")
            if not isinstance(questions, list) or not questions:
                problems.append(f"{at}: the quiz has no question.")
                continue
            for q_n, q in enumerate(questions, 1):
                q_at = f"{at}, question {q_n}"
                if not isinstance(q, dict):
                    problems.append(f"{q_at}: cannot be read.")
                    continue
                text(q.get("prompt"), q_at)
                text(q.get("explanation"), f"{q_at}, explanation")
                choices = q.get("choices")
                if not isinstance(choices, list) or len(choices) < 2:
                    problems.append(f"{q_at}: at least two answers are needed.")
                    continue
                for c in choices:
                    text(c, f"{q_at}, answers", 300)
                right = q.get("correct")
                if type(right) is not int or not 0 <= right < len(choices):
                    problems.append(f"{q_at}: the right answer is not given.")
    if problems:
        raise CourseFileError(problems)


def create_course(course, published):
    """Create one course. It never counts for the certificate of the three activities."""
    required = course.get("required_quiz")
    track = Track.objects.create(**_fields(
        slug=course["slug"], title=course["title"], summary=course["summary"], icon=course.get("icon", ""),
        order=course["order"], category=course["category"], level=Level.objects.get(code=course["level"]),
        required_quiz=Activity.objects.filter(slug=required).first() if required else None,
        counts_for_academy=course.get("academy", False), required_for_certificate=False, is_published=published))
    for i, a in enumerate(course["activities"], start=1):
        activity = Activity.objects.create(**_fields(
            track=track, order=i, slug=a["slug"], kind=a["kind"], title=a["title"], minutes=a["minutes"],
            intro=a.get("intro", EMPTY), body=a.get("body", EMPTY), counts_for_certificate=False,
            level=Level.objects.get(code=a["level"]) if a.get("level") else None))
        for qi, q in enumerate(a.get("questions", []), start=1):
            question = Question.objects.create(**_fields(
                activity=activity, order=qi, prompt=q["prompt"], explanation=q["explanation"]))
            for ci, text in enumerate(q["choices"]):
                Choice.objects.create(**_fields(
                    question=question, order=ci + 1, text=text, is_correct=ci == q["correct"]))
    return track


@transaction.atomic
def import_courses(data, replace_drafts=False):
    """Create the file's courses, unpublished. Returns (created tracks, [(title, reason it was left alone)]).

    A course already on the site is left alone. With `replace_drafts` it is replaced, but only while it is
    a draft that no learner has results in and that no other topic depends on.
    """
    check(data)
    created, skipped = [], []
    for course in data["courses"]:
        # A file from outside cannot lock topics or change what the Academy certificate asks for.
        course = {**course, "academy": False, "required_quiz": None}
        old = Track.objects.filter(slug=course["slug"]).first()
        if old:
            if not replace_drafts:
                reason = "already on the site"
            elif old.is_published:
                reason = "already published"
            elif old.activities.filter(attempts__isnull=False).exists():
                reason = "learners already have results in it"
            elif Track.objects.filter(required_quiz__track=old).exclude(pk=old.pk).exists():
                reason = "another topic waits for its quiz"
            else:
                reason = ""
            if reason:
                skipped.append((old.title_en or old.slug, reason))
                continue
            old.delete()
        taken = Activity.objects.filter(slug__in=[a["slug"] for a in course["activities"]]).first()
        if taken:
            raise CourseFileError([f"The web address “{taken.slug}” already belongs to another topic."])
        created.append(create_course(course, published=False))
    return created, skipped
