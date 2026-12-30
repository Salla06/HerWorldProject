from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class Survey(models.Model):
    """Questionnaires used to measure the pilot: baseline, endline, satisfaction, follow-ups.

    Baseline and endline should ask the SAME confidence questions so they can be compared.
    """

    class Kind(models.TextChoices):
        BASELINE = "baseline", _("Baseline (start of programme)")
        ENDLINE = "endline", _("Endline (end of programme)")
        SATISFACTION = "satisfaction", _("Satisfaction")
        FOLLOWUP_3M = "followup_3m", _("Follow-up after 3 months")
        FOLLOWUP_6M = "followup_6m", _("Follow-up after 6 months")
        OTHER = "other", _("Other")

    title = models.CharField(_("title"), max_length=160)
    slug = models.SlugField(_("web address"), unique=True)
    kind = models.CharField(_("type"), max_length=20, choices=Kind.choices)
    intro = models.TextField(_("introduction"), blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    open_to_learners = models.BooleanField(
        _("show on learners' page"), default=False,
        help_text=_("Untick for baseline (shown at step 1) or for surveys you send at a specific time."),
    )

    class Meta:
        verbose_name = _("survey")
        verbose_name_plural = _("surveys")

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("surveys:take", args=[self.slug])


class SurveyQuestion(models.Model):
    class Kind(models.TextChoices):
        SCALE = "scale", _("Scale 1–5")
        YESNO = "yesno", _("Yes / No")
        TEXT = "text", _("Free text")
        DEVICE = "device", _("Device (phone, tablet or computer)")

    class Device(models.TextChoices):
        PHONE = "phone", _("Phone")
        TABLET = "tablet", _("Tablet")
        COMPUTER = "computer", _("Computer")

    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, related_name="questions")
    order = models.PositiveIntegerField(_("order"), default=0)
    code = models.SlugField(
        _("short code"), max_length=40,
        help_text=_("Same code in baseline and endline = compared in the dashboard, e.g. 'conf_interview'."),
    )
    text = models.CharField(_("question"), max_length=300)
    kind = models.CharField(_("answer type"), max_length=10, choices=Kind.choices, default=Kind.SCALE)
    is_required = models.BooleanField(
        _("must be answered"), default=False,
        help_text=_("Tick for the questions of the registration questionnaire (type Baseline)."),
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("survey question")
        verbose_name_plural = _("survey questions")

    def __str__(self):
        return self.text

    def options(self):
        """[(stored value, label)] in display order; empty for free text."""
        if self.kind == self.Kind.SCALE:
            return [(str(i), str(i)) for i in range(1, 6)]
        if self.kind == self.Kind.YESNO:
            return [("yes", _("Yes")), ("no", _("No"))]
        if self.kind == self.Kind.DEVICE:
            return self.Device.choices
        return []


class SurveyResponse(models.Model):
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, related_name="responses")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="survey_responses")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("survey", "user")]
        verbose_name = _("survey response")
        verbose_name_plural = _("survey responses")

    def __str__(self):
        return f"{self.survey} · {self.created_at:%d.%m.%Y}"


class SurveyAnswer(models.Model):
    response = models.ForeignKey(SurveyResponse, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(SurveyQuestion, on_delete=models.CASCADE, related_name="answers")
    value = models.TextField(blank=True)

    def __str__(self):
        # Shown by the admin above each answer row: the question's short code, not the answer.
        return self.question.code

    def get_value_display(self):
        return dict(self.question.options()).get(self.value, self.value)

    def numeric(self):
        if self.question.kind == SurveyQuestion.Kind.SCALE:
            try:
                return int(self.value)
            except (TypeError, ValueError):
                return None
        if self.question.kind == SurveyQuestion.Kind.YESNO:
            return {"yes": 1, "no": 0}.get(self.value)
        return None
