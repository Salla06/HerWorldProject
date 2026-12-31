from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.translation import gettext as _

from accounts.decorators import members_only
from core.models import Resource, Vacancy

from .models import Guide


def _grouped(items, label):
    groups = {}
    for item in items:
        groups.setdefault(label(item), []).append(item)
    return groups


def _organisations():
    """Published organisations under their category, in the order of the team's guide."""
    groups = _grouped(Resource.objects.filter(is_published=True), lambda r: r.category)
    return [{"need": value, "label": label, "items": groups[value]}
            for value, label in Resource.Category.choices if value in groups]


def _needs(guides, organisations):
    """The answers to "What do you need?". Paperwork is an answer once a guide is published; until then its
    notice is shown with migration and documentation, so that no answer leads to an empty list."""
    needs = [{"need": "paperwork", "label": _("Paperwork, step by step")}] if guides else []
    needs += organisations
    if not any(group["need"] == Resource.Category.JOBS for group in organisations):
        needs.append({"need": Resource.Category.JOBS, "label": Resource.Category.JOBS.label})
    return needs


@members_only
def guide_list(request):
    """The "Help" page: paperwork guides, organisations and jobs on one page.

    These were three tabbed pages until 21 Dec 2026, when the owner merged them. Since 31 Dec 2026 the
    page asks one question first, "What do you need?", and living-tree.js shows only that part; the whole
    list is always sent, so nothing is lost without JavaScript. Members only (decision of 18 Dec 2026,
    confirmed 21 Dec 2026 for "Help near you").
    """
    today = timezone.localdate()
    guides = _grouped(Guide.objects.filter(is_published=True), lambda g: g.get_category_display())
    organisations = _organisations()
    return render(request, "guides/list.html", {
        "groups": guides,
        "organisations": organisations,
        "needs": _needs(guides, organisations),
        # The part about job websites carries the anchor when no organisation is listed under jobs.
        "jobs_only_here": not any(group["need"] == Resource.Category.JOBS for group in organisations),
        "vacancies": Vacancy.objects.filter(is_published=True).filter(
            Q(closes_on__isnull=True) | Q(closes_on__gte=today)),
    })


@members_only
def guide_detail(request, slug):
    qs = Guide.objects.all() if (request.user.is_authenticated and request.user.is_team) else Guide.objects.filter(is_published=True)
    guide = get_object_or_404(qs.prefetch_related("steps", "sources"), slug=slug)
    return render(request, "guides/detail.html", {"guide": guide})
