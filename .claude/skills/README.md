# Claude Code skills for HERworld

These skills are loaded by Claude Code when it works in this repository. They give it design and
UX guidance. They are not part of the website: Django never imports them and nothing here is
installed, served or deployed on purpose.

| Skill | What it gives | Use it for |
| --- | --- | --- |
| `ui-ux-pro-max/` | UX and accessibility rules, layout, typography and colour guidance, with a local searchable data set | reviewing or building pages and components |
| `design-system/` | token architecture (primitive, semantic, component) and component specs | keeping `static/css/style.css` tokens and shared components consistent |

## HERworld's own design rules come first

`docs/DESIGN.md` (the approved "Studio" direction) takes precedence over anything these skills
suggest. In particular:

- Use the HERworld palette, fonts, logo rules and spacing from `docs/DESIGN.md` and the tokens in
  `static/css/style.css`. Ignore the skills' generic palettes, font pairings and style presets.
- The site is Django templates with plain CSS and HTMX. Ignore advice written for Tailwind, React,
  shadcn or other stacks.
- No em dashes in interface text, content or documentation (owner's rule), whatever a skill's
  examples show.
- Do not load web fonts or images from outside the site. The skills' preview and slide scripts
  write HTML that links Google Fonts; use those files only as local previews.

Use the skills for what they are good at: UX checks, accessibility, hierarchy, states, empty and
error states, and token naming.

## Source and licence

Copied unchanged on 20 Dec 2026 from
[nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill),
commit `8509e35047841af7ea840330e6b583047bdbb724`, folder `.claude/skills/`. MIT licence, copyright
2024 Next Level Builder; a copy of the licence is in each skill folder. The other five skills of
that repository (`ui-styling`, `design`, `brand`, `banner-design`, `slides`) were left out on
purpose: see `docs/DECISIONS.md` (20 Dec 2026).

The files are kept as published so they can be updated from upstream; HERworld's rules live in this
README and in `docs/DESIGN.md`, not in edits to the skill files.

## What the scripts do

Checked before adding: the Python and Node scripts use only the standard library, need no install
step, and make no network requests. They read the local CSV and JSON data and print results or write
files you ask for. `design-system/scripts/fetch-background.py` only prints Pexels links; it does not
download anything. Running them is optional (Python 3 or Node), for example:

    python3 .claude/skills/ui-ux-pro-max/scripts/search.py "form error messages" --domain ux
