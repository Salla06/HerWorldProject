from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class MentorRequest(models.Model):
    class Topic(models.TextChoices):
        # The three specialists of the project lead's mentor request (20 Dec 2026). The older topics
        # below are kept so requests made before then still display; the form offers only these three.
        HR = "hr", _("HR specialist")
        SOCIAL_WORKER = "social_worker", _("Social worker")
        TEACHER = "teacher", _("Teacher")
        CV = "cv", _("My CV and job applications")
        INTERVIEW = "interview", _("Preparing for an interview")
        DOCUMENTS = "documents", _("Documents and paperwork")
        BUSINESS = "business", _("Starting a business")
        CAREER = "career", _("Choosing a career direction")
        OTHER = "other", _("Something else")

    class Status(models.TextChoices):
        NEW = "new", _("New")
        MATCHED = "matched", _("Mentor assigned")
        DONE = "done", _("Completed")
        CLOSED = "closed", _("Closed")

    class Contact(models.TextChoices):
        PHONE = "phone", _("Phone call")
        WHATSAPP = "whatsapp", _("WhatsApp")
        TELEGRAM = "telegram", _("Telegram")
        EMAIL = "email", _("Email")
        IN_PERSON = "in_person", _("In person")
        INSTAGRAM = "instagram", _("Instagram message")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mentor_requests",
                             verbose_name=_("learner"))
    topic = models.CharField(_("topic"), max_length=20, choices=Topic.choices)
    message = models.TextField(_("message"), blank=True)
    preferred_contact = models.CharField(_("how to contact me"), max_length=20, choices=Contact.choices,
                                         default=Contact.PHONE)
    status = models.CharField(_("status"), max_length=20, choices=Status.choices, default=Status.NEW)
    mentor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name="mentees", limit_choices_to={"role": "mentor"},
                               verbose_name=_("mentor"))
    team_notes = models.TextField(_("team notes (not visible to the learner)"), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("mentor request")
        verbose_name_plural = _("mentor requests")

    def __str__(self):
        return f"{self.user} · {self.get_topic_display()}"


class MentorSession(models.Model):
    request = models.ForeignKey(MentorRequest, on_delete=models.CASCADE, related_name="sessions")
    date = models.DateField(_("date"))
    minutes = models.PositiveIntegerField(_("duration (minutes)"), default=45)
    summary = models.TextField(_("what was worked on"), blank=True)

    class Meta:
        ordering = ["date"]
        verbose_name = _("mentoring session")
        verbose_name_plural = _("mentoring sessions")


class Referral(models.Model):
    """An introduction to an employer, service or training. Logged by the team.

    A referral is not a job: the outcome is tracked separately so the pilot report stays honest.
    """

    class Kind(models.TextChoices):
        EMPLOYER = "employer", _("Employer / job opening")
        TRAINING = "training", _("Training or course")
        NGO = "ngo", _("NGO or support service")
        LEGAL = "legal", _("Legal or documents help")
        BUSINESS = "business", _("Business support / microfinance")

    class Outcome(models.TextChoices):
        PENDING = "pending", _("Waiting for news")
        INTERVIEW = "interview", _("Got an interview")
        HIRED = "hired", _("Got the job / started")
        ENROLLED = "enrolled", _("Enrolled / received the service")
        NOT_SELECTED = "not_selected", _("Not selected")
        DECLINED = "declined", _("Learner decided not to continue")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="referrals",
                             verbose_name=_("learner"))
    kind = models.CharField(_("type"), max_length=20, choices=Kind.choices)
    organisation = models.CharField(_("organisation"), max_length=160)
    date = models.DateField(_("date of referral"))
    outcome = models.CharField(_("outcome"), max_length=20, choices=Outcome.choices, default=Outcome.PENDING)
    outcome_date = models.DateField(_("outcome date"), null=True, blank=True)
    notes = models.TextField(_("notes"), blank=True)
    logged_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name="+", verbose_name=_("logged by"))

    class Meta:
        ordering = ["-date"]
        verbose_name = _("referral")
        verbose_name_plural = _("referrals")

    def __str__(self):
        return f"{self.user} → {self.organisation}"
