import re

from django import template
from django.urls import translate_url
from django.utils.html import conditional_escape, urlize
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _

register = template.Library()


@register.simple_tag(takes_context=True)
def alt_url(context, lang):
    """The same page in another language (used by the language switcher and for Google's hreflang)."""
    request = context.get("request")
    if request is None:
        return f"/{lang}/"
    return translate_url(request.get_full_path(), lang)


# [text](address), as typed by the team. Only web, phone and email addresses become links.
_LINK = re.compile(r"\[([^\]\n]+)\]\(((?:https?://|tel:|mailto:)[^\s()<>\"]+)\)")


def _inline(text):
    """Escape one line, then turn [text](address) and bare addresses into links."""
    html, position = [], 0
    for m in _LINK.finditer(text):
        html.append(urlize(conditional_escape(text[position:m.start()]), nofollow=True))
        new_tab = ' target="_blank" rel="noopener nofollow"' if m[2].startswith("http") else ""
        html.append(f'<a href="{conditional_escape(m[2])}"{new_tab}>{conditional_escape(m[1])}</a>')
        position = m.end()
    html.append(urlize(conditional_escape(text[position:]), nofollow=True))
    return "".join(html)


# «Armenian words», then their translation or a note, as in: «Բարև ձեզ»։ • “Hello.”
_PHRASE = re.compile(r"^(«[^»]*[\u0531-\u0587][^»]*»[։:.]?)\s*(?:•\s*)?(.*)$")
# "1. Do this", with or without a "- " in front.
_STEP = re.compile(r"^\s*(?:[-•]\s+)?(\d{1,2})[.)]\s+(.+)$")
# Armenian words followed by their translation in brackets.
_STEP_PHRASE = re.compile(r"^([^()]*[\u0531-\u0587][^()]*?)\s*\(([^()\u0531-\u0587]+)\)\s*$")


def _phrase(match):
    """A sentence she can say or show: large, in Armenian, with its translation below."""
    note = f"<figcaption>{_inline(match[2])}</figcaption>" if match[2] else ""
    return f'<figure class="say"><blockquote lang="hy"><p>{_inline(match[1])}</p></blockquote>{note}</figure>'


def _steps(matches):
    """Numbered lines as a sequence drawn along a line, which colours in as she reads (pages.js)."""
    html = []
    for match in matches:
        phrase = _STEP_PHRASE.match(match[2])
        html.append(f'<li><span class="say-line" lang="hy">{_inline(phrase[1])}</span> '
                    f'<span class="tr">{_inline(phrase[2])}</span></li>' if phrase else f"<li>{_inline(match[2])}</li>")
    first = int(matches[0][1])
    start = f' start="{first}" style="--from:{first - 1}"' if first != 1 else ""
    return f'<ol class="walk" data-steps{start}>{"".join(html)}</ol>'


def _quote(lines):
    text = "<br>".join(_inline(ln.lstrip()[1:].strip()) for ln in lines)
    return f"<blockquote><p>{text}</p></blockquote>"


@register.filter
def rich(text):
    """Simple formatting for content written in the admin, without HTML.

    - an empty line starts a new paragraph
    - lines starting with "- " become a bulleted list
    - lines starting with "## " become a subheading
    - lines starting with "1. ", "2. " and so on become a drawn sequence of steps
    - lines starting with "> " become a framed example
    - "> «Armenian sentence» • translation" becomes a large sentence with its translation below
    - "! Title" followed by "> " lines hides the example until she opens it (model answers)
    - [text](https://address) and plain addresses become links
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
        if lines[0].startswith("! ") and len(lines) > 1 and all(ln.startswith(">") for ln in lines[1:]):
            html.append(f"<details><summary>{_inline(lines[0][2:].strip())}</summary>{_quote(lines[1:])}</details>")
        elif len(lines) == 1 and lines[0].startswith(">") and (phrase := _PHRASE.match(lines[0][1:].strip())):
            html.append(_phrase(phrase))
        elif all(steps := [_STEP.match(ln) for ln in lines]):
            html.append(_steps(steps))
        elif all(ln.startswith(">") for ln in lines):
            html.append(_quote(lines))
        elif all(ln.lstrip().startswith(("- ", "• ")) for ln in lines):
            html.append("<ul>" + "".join(f"<li>{_inline(ln.lstrip()[2:].strip())}</li>" for ln in lines) + "</ul>")
        else:
            html.append("<p>" + "<br>".join(_inline(ln) for ln in lines) + "</p>")
    return mark_safe("".join(html))


@register.filter
def duration(minutes):
    """35 -> "35 min", 118 -> "1 h 58 min", in the page's language."""
    hours, rest = divmod(int(minutes or 0), 60)
    if not hours:
        return _("%(minutes)s min") % {"minutes": rest}
    if not rest:
        return _("%(hours)s h") % {"hours": hours}
    return _("%(hours)s h %(minutes)s min") % {"hours": hours, "minutes": rest}


@register.filter
def get_item(d, key):
    return d.get(key) if hasattr(d, "get") else None


# Which main-menu item a page belongs to, by URL name. Used to mark the current item in the header.
_NAV_SECTIONS = {
    "core:home": "welcome",
    "learning:path": "home", "learning:area": "home",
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
