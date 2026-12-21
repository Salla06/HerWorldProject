from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticSitemap(Sitemap):
    i18n = True
    alternates = True
    x_default = True
    changefreq = "monthly"

    def items(self):
        # Only public pages: lessons, guides, help near you and jobs need an account
        # (members-only decision, 18 Dec 2026), so search engines would only reach the sign-up page.
        return ["core:home", "core:about", "core:team", "learning:tracks", "core:privacy", "core:connect",
                "accounts:register"]

    def location(self, item):
        return reverse(item)


SITEMAPS = {"static": StaticSitemap}
