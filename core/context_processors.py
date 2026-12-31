from django.conf import settings

from .assets import ASSETS_VERSION, page_version


def site(request):
    return {
        "SITE_URL": settings.SITE_URL,
        "INSTAGRAM_URL": settings.INSTAGRAM_URL,
        "ANALYTICS_SCRIPT_URL": settings.ANALYTICS_SCRIPT_URL,
        "ANALYTICS_DOMAIN": settings.ANALYTICS_DOMAIN,
        "ASSETS_VERSION": ASSETS_VERSION,
        "PAGE_VERSION": page_version(),
    }
