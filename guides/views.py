from django.shortcuts import get_object_or_404, render

from accounts.decorators import members_only

from .models import Guide


@members_only
def guide_list(request):
    guides = Guide.objects.filter(is_published=True)
    groups = {}
    for g in guides:
        groups.setdefault(g.get_category_display(), []).append(g)
    return render(request, "guides/list.html", {"groups": groups})


@members_only
def guide_detail(request, slug):
    qs = Guide.objects.all() if (request.user.is_authenticated and request.user.is_team) else Guide.objects.filter(is_published=True)
    guide = get_object_or_404(qs.prefetch_related("steps", "sources"), slug=slug)
    return render(request, "guides/detail.html", {"guide": guide})
