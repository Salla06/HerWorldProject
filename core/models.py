from django.db import models
from django.utils.translation import gettext_lazy as _


class TeamMember(models.Model):
    name = models.CharField(_("name"), max_length=120)
    role = models.CharField(_("role in HERworld"), max_length=160)
    bio = models.TextField(_("short bio"), blank=True)
    location = models.CharField(_("based in"), max_length=120, blank=True)
    photo = models.ImageField(_("photo"), upload_to="team/", blank=True)
    order = models.PositiveIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = _("team member")
        verbose_name_plural = _("team members")

    def __str__(self):
        return self.name

    @property
    def initials(self):
        return "".join(p[0] for p in self.name.split()[:2]).upper()


class Resource(models.Model):
    """Organisations and services that can help (NGOs, legal aid, childcare, training...)."""

    class Category(models.TextChoices):
        SUPPORT = "support", _("Support organisations")
        LEGAL = "legal", _("Legal help")
        TRAINING = "training", _("Training & courses")
        CHILDCARE = "childcare", _("Childcare")
        HEALTH = "health", _("Health & wellbeing")
        JOBS = "jobs", _("Job search")

    name = models.CharField(_("name"), max_length=160)
    category = models.CharField(_("category"), max_length=20, choices=Category.choices)
    description = models.TextField(_("what they offer"))
    url = models.URLField(_("website"), blank=True)
    logo = models.ImageField(_("logo"), upload_to="logos/", blank=True,
                             help_text=_("The organisation's own logo, as PNG or JPG. Shown next to its name."))
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    city = models.CharField(_("city"), max_length=80, blank=True)
    is_published = models.BooleanField(_("published"), default=True)
    order = models.PositiveIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["category", "order", "name"]
        verbose_name = _("resource")
        verbose_name_plural = _("community resources")

    def __str__(self):
        return self.name


class Vacancy(models.Model):
    """Opportunities the team has checked (jobs, internships, paid training)."""

    title = models.CharField(_("job title"), max_length=160)
    employer = models.CharField(_("employer"), max_length=160)
    city = models.CharField(_("city"), max_length=80, blank=True)
    description = models.TextField(_("description"), blank=True)
    languages = models.CharField(_("languages needed"), max_length=120, blank=True)
    url = models.URLField(_("link to apply"))
    closes_on = models.DateField(_("closing date"), null=True, blank=True)
    is_published = models.BooleanField(_("published"), default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("vacancy")
        verbose_name_plural = _("vacancies")

    def __str__(self):
        return f"{self.title} · {self.employer}"


class Feedback(models.Model):
    name = models.CharField(_("name (optional)"), max_length=80, blank=True)
    rating = models.PositiveSmallIntegerField(_("rating"), null=True, blank=True)
    message = models.TextField(_("message"))
    page = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_handled = models.BooleanField(_("handled"), default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("feedback message")
        verbose_name_plural = _("feedback messages")

    def __str__(self):
        return self.message[:60]
