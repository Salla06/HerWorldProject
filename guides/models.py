from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Guide(models.Model):
    """A step-by-step paperwork guide (residence permit, passport, registration, benefits...).

    Rules change: every guide shows when it was last checked and links to the official source.
    A guide is only shown on the website once 'published' is ticked.
    """

    class Category(models.TextChoices):
        DOCUMENTS = "documents", _("Documents & residence")
        WORK = "work", _("Work & business")
        SOCIAL = "social", _("Social support & benefits")
        HEALTH = "health", _("Health")
        CHILDREN = "children", _("Children & school")
        DAILY = "daily", _("Daily life")

    title = models.CharField(_("title"), max_length=160)
    slug = models.SlugField(_("web address"), unique=True)
    category = models.CharField(_("category"), max_length=20, choices=Category.choices)
    summary = models.TextField(_("who this is for, in one or two sentences"))
    you_need = models.TextField(_("what to bring"), blank=True, help_text=_("One item per line."))
    cost_and_time = models.CharField(_("cost and time"), max_length=200, blank=True)
    where = models.TextField(_("where to go / who to contact"), blank=True)
    last_checked = models.DateField(_("last checked on"), default=timezone.localdate)
    checked_by = models.CharField(_("checked by"), max_length=120, blank=True)
    is_published = models.BooleanField(
        _("published"), default=False,
        help_text=_("Only publish after someone has checked every step against the official source."),
    )
    order = models.PositiveIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["category", "order", "title"]
        verbose_name = _("paperwork guide")
        verbose_name_plural = _("paperwork guides")

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("guides:detail", args=[self.slug])

    def items_needed(self):
        return [line.strip("-• ").strip() for line in self.you_need.splitlines() if line.strip()]


class GuideStep(models.Model):
    guide = models.ForeignKey(Guide, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveIntegerField(_("order"), default=0)
    title = models.CharField(_("step"), max_length=200)
    details = models.TextField(_("details"), blank=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("step")
        verbose_name_plural = _("steps")

    def __str__(self):
        return self.title


class GuideSource(models.Model):
    guide = models.ForeignKey(Guide, on_delete=models.CASCADE, related_name="sources")
    label = models.CharField(_("name of the source"), max_length=200)
    url = models.URLField(_("link"))

    class Meta:
        verbose_name = _("official source")
        verbose_name_plural = _("official sources")

    def __str__(self):
        return self.label
