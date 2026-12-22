from django import template
from django.urls import translate_url
from django.utils.html import conditional_escape, urlize
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag(takes_context=True)
def alt_url(context, lang):
    """The same page in another language (used by the language switcher and for Google's hreflang)."""
    request = context.get("request")
    if request is None:
        return f"/{lang}/"
    return translate_url(request.get_full_path(), lang)


@register.filter
def rich(text):
    """Simple formatting for content written in the admin, without HTML.

    - an empty line starts a new paragraph
    - lines starting with "- " become a bulleted list
    - lines starting with "## " become a subheading
    - links are made clickable
    """
    if not text:
        return ""
    html = []
    for block in str(text).replace("\r\n", "\n").split("\n\n"):
        lines = [ln for ln in block.split("\n") if ln.strip()]
        # A "## " heading may be followed directly by its text, without an empty line.
        if lines and lines[0].startswith("## "):
            html.append(f"<h2>{conditional_escape(lines[0][3:].strip())}</h2>")
            lines = lines[1:]
        if not lines:
            continue
        if all(ln.lstrip().startswith(("- ", "• ")) for ln in lines):
            items = "".join(
                f"<li>{urlize(conditional_escape(ln.lstrip()[2:].strip()), nofollow=True)}</li>" for ln in lines
            )
            html.append(f"<ul>{items}</ul>")
        else:
            body = "<br>".join(urlize(conditional_escape(ln), nofollow=True) for ln in lines)
            html.append(f"<p>{body}</p>")
    return mark_safe("".join(html))


@register.filter
def get_item(d, key):
    return d.get(key) if hasattr(d, "get") else None


# Which main-menu item a page belongs to, by URL name. Used to mark the current item in the header.
_NAV_SECTIONS = {
    "core:home": "welcome",
    "learning:path": "home",
    "learning:tracks": "learn", "learning:track": "learn", "learning:activity": "learn",
    "guides:list": "help", "guides:detail": "help",
    "core:about": "about",
}


@register.simple_tag(takes_context=True)
def nav_section(context):
    """The header section of the current page ("welcome", "home", "learn", "help", "about" or "")."""
    request = context.get("request")
    match = getattr(request, "resolver_match", None)
    section = _NAV_SECTIONS.get(match.view_name, "") if match else ""
    # Learners have no Learn item (21 Dec 2026): topics and lessons belong to their Home.
    user = getattr(request, "user", None)
    if section == "learn" and user is not None and user.is_authenticated:
        return "home"
    return section
