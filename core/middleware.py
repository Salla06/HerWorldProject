from django.http import HttpResponse
from django.utils import translation

from .assets import page_version


class AssetVersionMiddleware:
    """A tab opened before an update loads its next page whole instead of keeping the old styles.

    Only page changes made by hx-boost are concerned. A form is always handled first: the answer to it is
    normally a redirect, and it is the page after the redirect that is loaded whole, so nothing is sent twice.
    Tabs opened before this check existed send no version and count as outdated.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (request.method == "GET" and request.headers.get("HX-Boosted") == "true"
                and request.headers.get("X-Page-Version") != page_version()):
            # Before the view runs, so that a message for her ("Your password is changed") waits for the real page.
            return HttpResponse(status=204, headers={"HX-Redirect": request.get_full_path(),
                                                     "Cache-Control": "no-store"})
        return self.get_response(request)


class TeamAreaLanguageMiddleware:
    """The admin and the team dashboard are always shown in English.

    Why: the team area's own labels (menus, field names, dashboard) are written in English and
    only partly translated, while Django and Unfold ship complete Armenian and Russian
    translations. Following the visitor's public-site language therefore produced pages that
    mixed two languages. Content itself is still edited in all three languages (HY/RU/EN tabs).
    If the team area is fully translated one day, remove this middleware and turn
    UNFOLD["SHOW_LANGUAGES"] back on.
    """

    TEAM_PREFIXES = ("/admin/", "/team/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(self.TEAM_PREFIXES):
            translation.activate("en")
            request.LANGUAGE_CODE = "en"
        return self.get_response(request)
