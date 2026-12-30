from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from accounts.decorators import members_only
from core.models import Resource, Vacancy

from .models import Guide


def _grouped(items, label):
    groups = {}
    for item in items:
        groups.setdefault(label(item), []).append(item)
    return groups


def _resources_by_section():
    """Published organisations under their category, in the order of the team's guide."""
    groups = _grouped(Resource.objects.filter(is_published=True), lambda r: r.category)
    return {label: groups[value] for value, label in Resource.Category.choices if value in groups}


@members_only
def guide_list(request):
    """The "Help" page: paperwork guides, help near you and jobs, as three sections of one page.

    These were three tabbed pages until 21 Dec 2026; the owner merged them so a learner finds
    everything by scrolling one page (jump buttons at the top). Members only (decision of
    18 Dec 2026, confirmed 21 Dec 2026 for "Help near you").
    """
    today = timezone.localdate()
    return render(request, "guides/list.html", {
        "groups": _grouped(Guide.objects.filter(is_published=True), lambda g: g.get_category_display()),
        "resource_groups": _resources_by_section(),
        "vacancies": Vacancy.objects.filter(is_published=True).filter(
            Q(closes_on__isnull=True) | Q(closes_on__gte=today)),
    })


@members_only
def guide_detail(request, slug):
    qs = Guide.objects.all() if (request.user.is_authenticated and request.user.is_team) else Guide.objects.filter(is_published=True)
    guide = get_object_or_404(qs.prefetch_related("steps", "sources"), slug=slug)
    return render(request, "guides/detail.html", {"guide": guide})
