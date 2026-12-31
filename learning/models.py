from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class Level(models.Model):
    """How hard a topic or quiz is, and what that means for access (owner's brief, 30 Dec 2026).

    A table rather than fixed choices, so the team can add a level or change a pass mark in the
    admin without a developer. The rules themselves are applied in learning/access.py.
    """

    code = models.SlugField(_("short code"), unique=True)
    name = models.CharField(_("name"), max_length=60)
    order = models.PositiveIntegerField(_("order"), default=0, help_text=_("Easiest first."))
    pass_percent = models.PositiveSmallIntegerField(
        _("pass mark (%)"), validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text=_("Share of questions she must get right on the first try to pass a quiz of this level. "
                    "Passing is only needed when the quiz opens another topic."),
    )
    open_to_visitors = models.BooleanField(
        _("open without an account"), default=False,
        help_text=_("Tick for introductory levels only: anyone can then open these topics without signing in."),
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("level")
        verbose_name_plural = _("levels")

    def __str__(self):
        return self.name


class Track(models.Model):
    """A learning track, e.g. "Everyday Armenian" or "Preparing for a job interview".

    A track is an ordered list of activities (lessons, quizzes, scenarios, Minecraft sessions).
    Text fields exist in every language (title_hy, title_ru, title_en...).
    """

    class Step(models.TextChoices):
        LEARN = "learn", _("Step 2 · Learn")
        PRACTISE = "practise", _("Step 3 · Practise")

    class Category(models.TextChoices):
        """The four learning areas of the curriculum, in the order they are shown (31 Dec 2026).

        An area with no published topic is not shown to visitors (owner's decision, 25 Dec 2026). A learner
        always sees all four, because the certificate asks for them.
        """
        PRACTICAL = "practical", _("Practical Integration")
        SOCIAL = "social", _("Social Integration")
        ECONOMIC = "economic", _("Economic Integration")
        EMPOWERMENT = "empowerment", _("Personal Empowerment")

    title = models.CharField(_("title"), max_length=120)
    slug = models.SlugField(_("web address"), unique=True)
    summary = models.TextField(_("short description"), blank=True)
    icon = models.CharField(_("icon"), max_length=8, blank=True, help_text=_("One emoji, e.g. 🗣️"))
    step = models.CharField(_("path step"), max_length=20, choices=Step.choices, default=Step.LEARN)
    category = models.CharField(
        _("learning area"), max_length=20, choices=Category.choices,
        help_text=_("Groups the topics on the home page, the Learn page and a learner's Home. An area shows up "
                    "once it has a published topic."),
    )
    level = models.ForeignKey(Level, on_delete=models.PROTECT, related_name="tracks", verbose_name=_("level"))
    # PROTECT: deleting a quiz that guards a topic would silently open the topic to every member.
    required_quiz = models.ForeignKey(
        "Activity", on_delete=models.PROTECT, null=True, blank=True, related_name="unlocks",
        limit_choices_to={"kind": "quiz"}, verbose_name=_("quiz to pass first"),
        help_text=_("Empty = no quiz needed. Otherwise the topic stays locked until she passes this quiz, "
                    "with the pass mark of the quiz's level."),
    )
    order = models.PositiveIntegerField(_("order"), default=0)
    counts_for_academy = models.BooleanField(
        _("listed on old Academy certificates"), default=False,
        help_text=_("Only for the public check page of Academy certificates given before 2027. No new ones are made."))
    required_for_certificate = models.BooleanField(
        _("listed on the first certificates"), default=False,
        help_text=_("Only for the public check page of the first HERworld certificates. No new ones are made."))
    is_published = models.BooleanField(_("published"), default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("track")
        verbose_name_plural = _("tracks")

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("learning:track", args=[self.slug])

    def clean(self):
        # Two topics waiting for each other's quiz could never be opened by anyone.
        quiz, seen = self.required_quiz, set()
        while quiz is not None:
            if quiz.track_id == self.pk or quiz.track_id in seen:
                raise ValidationError({"required_quiz": _(
                    "This quiz is inside this topic, or behind it, so nobody could ever open the topic.")})
            seen.add(quiz.track_id)
            quiz = quiz.track.required_quiz

    def published_activities(self):
        return self.activities.filter(is_published=True)

    def activities_for(self, user):
        """What `user` may open: the team also previews activities that are not published yet."""
        return self.activities.all() if user.is_authenticated and user.is_team else self.published_activities()


class Activity(models.Model):
    class Kind(models.TextChoices):
        LESSON = "lesson", _("Lesson (read or listen)")
        QUIZ = "quiz", _("Quiz")
        SCENARIO = "scenario", _("Everyday scenario (simulation)")
        MINECRAFT = "minecraft", _("Minecraft Education session")

    # Visitors can use everything in an introductory topic except Minecraft sessions, whose places are
    # booked by name (owner's brief, 30 Dec 2026; lessons needed an account before). Only accepted
    # pilot participants have results saved. Topics of other levels: see learning/access.py.
    KINDS_OPEN_TO_VISITORS = (Kind.LESSON, Kind.QUIZ, Kind.SCENARIO)

    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="activities", verbose_name=_("track"))
    order = models.PositiveIntegerField(_("order"), default=0)
    kind = models.CharField(_("type"), max_length=20, choices=Kind.choices, default=Kind.LESSON)
    title = models.CharField(_("title"), max_length=160)
    slug = models.SlugField(_("web address"), unique=True)
    level = models.ForeignKey(
        Level, on_delete=models.PROTECT, null=True, blank=True, related_name="activities",
        verbose_name=_("quiz level"),
        help_text=_("Quizzes only. Empty = the level of the topic. The level sets the pass mark."),
    )
    intro = models.TextField(_("introduction"), blank=True, help_text=_("One or two short sentences."))
    body = models.TextField(
        _("content"), blank=True,
        help_text=_("Main text. Use short sentences. Leave an empty line between paragraphs. "
                    "Lines starting with '- ' become a list."),
    )
    notice = models.CharField(
        _("notice shown before starting"), max_length=300, blank=True,
        help_text=_("Optional, e.g. 'This is a practice exercise. It does not replace the official test.'"),
    )
    source_label = models.CharField(_("source link text"), max_length=160, blank=True,
                                    help_text=_("e.g. 'Read Articles 20-22 of the Constitution'"))
    source_url = models.URLField(_("source link"), blank=True,
                                 help_text=_("An official page that backs up the content. Opens in a new tab."))
    audio = models.FileField(_("audio version"), upload_to="audio/", blank=True,
                             help_text=_("Optional MP3 of the content being read aloud."))
    video_url = models.URLField(_("video link"), blank=True)
    minutes = models.PositiveIntegerField(_("minutes needed"), default=5)
    script = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        limit_choices_to={"kind": "scenario"}, verbose_name=_("scene script"),
        help_text=_("Minecraft sessions only: the website scenario whose dialogue is played in Minecraft."),
    )
    # Not read any more since 31 Dec 2026: the certificate and the consultation go by area (learning/progress.py).
    # Kept, and hidden from the admin, until the owner agrees to drop the column.
    counts_for_certificate = models.BooleanField(_("counted for the first certificates"), default=False, editable=False)
    is_published = models.BooleanField(_("published"), default=True)

    class Meta:
        ordering = ["track__order", "order", "id"]
        verbose_name = _("activity")
        verbose_name_plural = _("activities")

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("learning:activity", args=[self.slug])

    @property
    def has_questions(self):
        return self.kind in (self.Kind.QUIZ, self.Kind.SCENARIO)

    @property
    def is_open_to_visitors(self):
        return self.kind in self.KINDS_OPEN_TO_VISITORS

    @property
    def pass_percent(self):
        return (self.level or self.track.level).pass_percent

    @property
    def is_live(self):
        return self.is_published and self.track.is_published

    def next_activity(self, user):
        return (self.track.activities_for(user)
                .filter(models.Q(order__gt=self.order) | models.Q(order=self.order, id__gt=self.id))
                .first())


class Question(models.Model):
    """A quiz question or one moment of a scenario."""

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="questions")
    order = models.PositiveIntegerField(_("order"), default=0)
    character = models.CharField(_("character name"), max_length=60, blank=True,
                                 help_text=_("Scenarios only, e.g. 'Cashier'."))
    character_line = models.CharField(
        _("what the character says (in Armenian)"), max_length=300, blank=True,
        help_text=_("Shown in Armenian to every learner, with the translation below it."),
    )
    scene_title = models.CharField(
        _("scene title"), max_length=120, blank=True,
        help_text=_("Scenarios only: a short name for the place, e.g. 'Window 3'."),
    )
    image = models.ImageField(
        _("scene picture"), upload_to="scenes/", blank=True,
        help_text=_("Scenarios only: one picture per scene. Without one, the description below is shown instead."),
    )
    image_alt = models.CharField(
        _("picture description"), max_length=200, blank=True,
        help_text=_("Describes the scene for screen readers, e.g. 'A ticket machine beside the waiting area.'"),
    )
    prompt = models.TextField(_("question or situation"))
    explanation = models.TextField(
        _("explanation"), blank=True,
        help_text=_("Quizzes: shown after every answer, right or wrong, so she learns why."),
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("question")
        verbose_name_plural = _("questions")

    def __str__(self):
        return self.prompt[:80]


class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    order = models.PositiveIntegerField(_("order"), default=0)
    text = models.CharField(_("answer"), max_length=300)
    phrase = models.CharField(
        _("Armenian phrase to practise"), max_length=300, blank=True,
        help_text=_("Optional. Shown above the answer, e.g. «Հա, մի հատ փոքր, խնդրում եմ։»"),
    )
    is_correct = models.BooleanField(
        _("best answer"), default=False,
        help_text=_("Quizzes: the right answer. Scenarios: this reply lets her go on to the next scene."),
    )
    feedback = models.CharField(_("feedback shown after choosing"), max_length=400, blank=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("answer choice")
        verbose_name_plural = _("answer choices")

    def __str__(self):
        return self.text


class MinecraftSession(models.Model):
    """A facilitated Minecraft Education workshop linked to an activity."""

    activity = models.ForeignKey(
        Activity, on_delete=models.CASCADE, related_name="sessions",
        limit_choices_to={"kind": Activity.Kind.MINECRAFT}, verbose_name=_("activity"),
    )
    starts_at = models.DateTimeField(_("date and time"))
    place = models.CharField(_("place"), max_length=160, help_text=_("e.g. 'Online' or the partner centre address"))
    join_instructions = models.TextField(
        _("how to join"), blank=True,
        help_text=_("Shown only to registered learners: device needed, join-code steps, who to call."),
    )
    capacity = models.PositiveIntegerField(_("places"), default=10)
    facilitator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="facilitated_sessions", verbose_name=_("facilitator"))
    registered = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="minecraft_registrations",
                                        verbose_name=_("registered learners"))
    attended = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="minecraft_attendance",
        verbose_name=_("learners who attended"),
        help_text=_("Tick after the session. Attending completes the activity for the learner."),
    )

    class Meta:
        ordering = ["starts_at"]
        verbose_name = _("Minecraft session")
        verbose_name_plural = _("Minecraft sessions")

    def __str__(self):
        return f"{self.activity} · {self.starts_at:%d.%m.%Y %H:%M}"

    @property
    def places_left(self):
        return max(self.capacity - self.registered.count(), 0)


class Attempt(models.Model):
    """A learner's progress on one activity (the best result is kept).

    `score` out of `total` is what she got right on the first try, in her best run. Everyone who
    finishes a quiz has found every answer, so this is the only score that says anything.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attempts")
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="attempts")
    score = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    tries = models.PositiveIntegerField(_("attempts"), default=0,
                                        help_text=_("How many times she finished this quiz or these scenes."))
    completed_at = models.DateTimeField(null=True, blank=True)
    # Set once and never cleared: a worse retake or a stricter pass mark must not lock a topic again.
    passed_at = models.DateTimeField(_("quiz passed on"), null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("user", "activity")]
        verbose_name = _("progress record")
        verbose_name_plural = _("progress records")

    def __str__(self):
        return f"{self.user} · {self.activity}"
