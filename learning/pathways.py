"""Learning pathways: the published topics grouped by category, for the home page, the Learn page and a learner's Home."""
from django.db.models import Prefetch
from django.utils.translation import gettext_lazy as _

from .access import lock_for
from .models import Activity, Track

DESCRIPTIONS = {
    Track.Category.EVERYDAY: _("Know the country and handle daily situations."),
    Track.Category.DIGITAL: _("Use your phone and the internet safely."),
    Track.Category.CAREER: _("Find work and talk about your experience."),
    Track.Category.ENTREPRENEURSHIP: _("Turn an idea into a small business."),
    Track.Category.PERSONAL: _("Grow your confidence and look after yourself."),
}


def _by_category(items, category_of):
    """Group items into the categories' fixed order. A category with nothing in it is left out,
    so nobody opens an empty one."""
    groups = {}
    for item in items:
        groups.setdefault(category_of(item), []).append(item)
    return [{"category": category, "name": category.label, "description": DESCRIPTIONS[category], "tracks": groups[category]}
            for category in Track.Category if category in groups]


def learning_pathways(user):
    """For visitors: each category with its published topics and their published activities."""
    published = Activity.objects.filter(is_published=True)
    tracks = (Track.objects.filter(is_published=True).select_related("level", "required_quiz__track")
              .prefetch_related(Prefetch("activities", queryset=published, to_attr="open_activities")))
    for track in tracks:
        track.lock = lock_for(user, track)
    return _by_category(tracks, lambda track: track.category)


def pathways_with_progress(rows):
    """For a learner's Home: the same categories, holding rows from progress.tracks_with_progress.

    Topics are numbered through the whole page, not from 01 again in each category.
    """
    pathways = _by_category(rows, lambda row: row["track"].category)
    for number, row in enumerate((row for p in pathways for row in p["tracks"]), 1):
        row["number"] = number
    return pathways
