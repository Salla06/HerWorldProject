"""Learning pathways: the published topics grouped by category, for the home page, the Learn page and a learner's Home."""
from django.db.models import Prefetch
from django.utils.translation import gettext_lazy as _

from .access import lock_for
from .models import Activity, Track

DESCRIPTIONS = {
    Track.Category.PRACTICAL: _("Handle everyday life, documents and digital services in Armenia."),
    Track.Category.SOCIAL: _("Speak with people and find support around you."),
    Track.Category.ECONOMIC: _("Find work or turn an idea into a small business."),
    Track.Category.EMPOWERMENT: _("Know your rights, stay safe and trust your strengths."),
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


def areas_with_courses(areas, rows):
    """For a learner's Home: all four areas in order, each with its courses and what is left to do.

    `areas` come from progress.area_progress, `rows` from progress.tracks_with_progress. Unlike the public pages,
    an area without a published course stays, because the certificate asks for all four.
    """
    result = []
    for area in areas:
        courses = [row for row in rows if row["track"].category == area["category"]]
        result.append({
            "category": str(area["category"]), "name": area["name"], "description": DESCRIPTIONS[area["category"]],
            "courses": courses,
            "finished": sum(row["finished"] for row in courses),
            "total": len(courses),
            "minutes_left": sum(row["minutes_left"] for row in courses),
            "counts": area["done"],  # towards the certificate
        })
    return result
