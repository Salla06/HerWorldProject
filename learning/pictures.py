"""Which drawing goes with which area and course on a learner's pages (docs/DESIGN.md, "The town")."""
from django.utils.translation import gettext_lazy as _

from .models import Track

# What the landscape in static/img/places/<area>.png shows. They are drawings, made by scripts/draw_places.py.
PLACES = {
    Track.Category.PRACTICAL: _("Yerevan, with Mount Ararat behind the rooftops"),
    Track.Category.SOCIAL: _("Forest hills and a village near Dilijan"),
    Track.Category.ECONOMIC: _("Lake Sevan and its monastery"),
    Track.Category.EMPOWERMENT: _("Vineyards in the Ararat valley"),
}

# Courses with their own drawing in static/img/courses/<web address of the course>.svg.
# A course the team adds later shows the open book until it gets one.
DRAWN = {
    "life-in-armenia", "useful-apps", "administrative-procedures", "digital-confidence", "digital-confidence-and-safety",
    "a-day-in-herworld", "everyday-armenian", "communicating-with-confidence",
    "job-interview", "choose-a-role", "find-vacancies", "write-your-cv", "apply-and-call", "interview-practice-course",
    "academy-final", "introduction-to-entrepreneurship", "womens-rights", "recognising-your-strengths",
}


def course_picture(slug):
    return f"img/courses/{slug if slug in DRAWN else 'any'}.svg"
