from django.conf import settings


def site(request):
    return {
        "SITE_URL": settings.SITE_URL,
        "INSTAGRAM_URL": settings.INSTAGRAM_URL,
        "ANALYTICS_SCRIPT_URL": settings.ANALYTICS_SCRIPT_URL,
        "ANALYTICS_DOMAIN": settings.ANALYTICS_DOMAIN,
    }
