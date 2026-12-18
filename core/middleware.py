from django.utils import translation


class TeamAreaLanguageMiddleware:
    """The admin and team dashboard open in English unless the person picked another language."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(("/admin/", "/team/")) and "django_language" not in request.COOKIES:
            translation.activate("en")
            request.LANGUAGE_CODE = "en"
        return self.get_response(request)
