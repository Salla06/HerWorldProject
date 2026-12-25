from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class Track(models.Model):
    """A learning track, e.g. "Everyday Armenian" or "Preparing for a job interview".

    A track is an ordered list of activities (lessons, quizzes, scenarios, Minecraft sessions).
    Text fields exist in every language (title_hy, title_ru, title_en...).
    """

    class Step(models.TextChoices):
        LEARN = "learn", _("Step 2 · Learn")
        PRACTISE = "practise", _("Step 3 · Practise")

    class Category(models.TextChoices):
        """Learning pathways, in the order they are shown to visitors.

        A category with no published topic is not shown (owner's decision, 25 Dec 2026), so the last
        two can stay in this list until their first topic is ready.
        """
        EVERYDAY = "everyday", _("Everyday life")
        DIGITAL = "digital", _("Digital skills")
        CAREER = "career", _("Career development")
        ENTREPRENEURSHIP = "entrepreneurship", _("Entrepreneurship")
        PERSONAL = "personal", _("Personal development")

    title = models.CharField(_("title"), max_length=120)
    slug = models.SlugField(_("web address"), unique=True)
    summary = models.TextField(_("short description"), blank=True)
    icon = models.CharField(_("icon"), max_length=8, blank=True, help_text=_("One emoji, e.g. 🗣️"))
    step = models.CharField(_("path step"), max_length=20, choices=Step.choices, default=Step.LEARN)
    category = models.CharField(
        _("learning pathway"), max_length=20, choices=Category.choices,
        help_text=_("Groups the topics on the home page, the Learn page and a learner's Home. A pathway shows up "
                    "once it has a published topic."),
    )
    order = models.PositiveIntegerField(_("order"), default=0)
    required_for_certificate = models.BooleanField(_("required for the certificate"), default=True)
    is_published = models.BooleanField(_("published"), default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("track")
        verbose_name_plural = _("tracks")

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("learning:track", args=[self.slug])

    def published_activities(self):
        return self.activities.filter(is_published=True)


class Activity(models.Model):
    class Kind(models.TextChoices):
        LESSON = "lesson", _("Lesson (read or listen)")
        QUIZ = "quiz", _("Quiz")
        SCENARIO = "scenario", _("Everyday scenario (simulation)")
        MINECRAFT = "minecraft", _("Minecraft Education session")

    # Quizzes and scenes can be tried by anyone, in practice mode (owner's decision, 20 Dec 2026):
    # only accepted pilot participants have results saved. Lessons and Minecraft stay for members.
    KINDS_OPEN_TO_VISITORS = (Kind.QUIZ, Kind.SCENARIO)

    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="activities", verbose_name=_("track"))
    order = models.PositiveIntegerField(_("order"), default=0)
    kind = models.CharField(_("type"), max_length=20, choices=Kind.choices, default=Kind.LESSON)
    title = models.CharField(_("title"), max_length=160)
    slug = models.SlugField(_("web address"), unique=True)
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
    counts_for_certificate = models.BooleanField(_("counts for the certificate"), default=True)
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

    def next_activity(self):
        return (self.track.published_activities()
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
    """A learner's progress on one activity (the best result is kept)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attempts")
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="attempts")
    score = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("user", "activity")]
        verbose_name = _("progress record")
        verbose_name_plural = _("progress records")

    def __str__(self):
        return f"{self.user} · {self.activity}"
