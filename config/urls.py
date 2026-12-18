from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.templatetags.static import static as static_url
from django.urls import include, path, re_path
from django.views.static import serve as serve_media
from django.views.generic import RedirectView

from core import views as core_views
from core.sitemaps import SITEMAPS

# Not translated
urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),  # language switcher
    path("robots.txt", core_views.robots_txt),
    path("favicon.ico", RedirectView.as_view(url=static_url("img/favicon-48.png"), permanent=False)),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="django.contrib.sitemaps.views.sitemap"),
    path("team/", include("core.team_urls")),
]

# Every public page exists in /hy/, /ru/ and /en/ — good for Google and for sharing links
urlpatterns += i18n_patterns(
    path("", include("core.urls")),
    path("", include("accounts.urls")),
    path("", include("learning.urls")),
    path("guides/", include("guides.urls")),
    path("mentor/", include("mentoring.urls")),
    path("survey/", include("surveys.urls")),
    path("certificate/", include("certificates.urls")),
    prefix_default_language=True,
)

# Uploaded files (lesson audio, team photos). Fine for a pilot-sized site; move to object storage if it grows.
urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve_media, {"document_root": settings.MEDIA_ROOT})]
