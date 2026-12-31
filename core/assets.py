"""Which version of the style and script files the site is serving.

Pages are changed by htmx (`hx-boost`), which swaps the <body> and keeps the <head>. A tab left open while a
new version is deployed would therefore show new pages with the old style file. Every page tells its version
to htmx (`hx-headers` in templates/base.html) and `core.middleware.AssetVersionMiddleware` compares it.
"""
from functools import lru_cache
from hashlib import sha256

from django.templatetags.static import static

# Bump it when one of these files changes. It ends each address as ?v=, for development, where names are not hashed.
ASSETS_VERSION = "2026-12-31-lower"
# Every style and script file loaded in the <head> of templates/base.html.
ASSETS = ("css/style.css", "js/htmx.min.js", "js/forms.js", "js/living-tree.js", "js/town.js", "js/walk.js", "js/pages.js")


@lru_cache(maxsize=1)
def page_version():
    """Changes only when a file changes: in production the addresses contain a hash of each file."""
    addresses = [ASSETS_VERSION, *(static(name) for name in ASSETS)]
    return sha256(" ".join(addresses).encode()).hexdigest()[:12]
