from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from guides.models import Guide
from learning.models import Track


class StaticSitemap(Sitemap):
    i18n = True
    alternates = True
    x_default = True
    changefreq = "monthly"

    def items(self):
        return ["core:home", "core:about", "core:team", "core:community", "core:vacancies",
                "guides:list", "learning:tracks", "core:privacy", "accounts:register"]

    def location(self, item):
        return reverse(item)


class TrackSitemap(Sitemap):
    i18n = True
    alternates = True
    x_default = True

    def items(self):
        return Track.objects.filter(is_published=True)


class GuideSitemap(Sitemap):
    i18n = True
    alternates = True
    x_default = True

    def items(self):
        return Guide.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.last_checked


SITEMAPS = {"static": StaticSitemap, "tracks": TrackSitemap, "guides": GuideSitemap}
