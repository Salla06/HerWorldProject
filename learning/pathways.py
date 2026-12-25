"""Learning pathways: the published topics grouped by category, for the home page and the Learn page."""
from django.db.models import Prefetch
from django.utils.translation import gettext_lazy as _

from .models import Activity, Track

DESCRIPTIONS = {
    Track.Category.EVERYDAY: _("Know the country and handle daily situations."),
    Track.Category.DIGITAL: _("Use your phone and the internet safely."),
    Track.Category.CAREER: _("Find work and talk about your experience."),
    Track.Category.ENTREPRENEURSHIP: _("Turn an idea into a small business."),
    Track.Category.PERSONAL: _("Grow your confidence and look after yourself."),
}


def learning_pathways():
    """Categories in their fixed order, each with its published topics and their published activities.

    A category without a published topic is left out, so nobody opens an empty one.
    """
    published = Activity.objects.filter(is_published=True)
    by_category = {}
    for track in (Track.objects.filter(is_published=True)
                  .prefetch_related(Prefetch("activities", queryset=published, to_attr="open_activities"))):
        by_category.setdefault(track.category, []).append(track)
    return [{"name": category.label, "description": DESCRIPTIONS[category], "tracks": by_category[category]}
            for category in Track.Category if category in by_category]
