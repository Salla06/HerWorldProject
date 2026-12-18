from django.utils import translation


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
