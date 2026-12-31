# Design system: "Studio"

The website's visual identity. Code: `static/css/style.css` (tokens at the top), pixel art in
`static/img/`. Keep this file in sync when you change a colour, a font or a shared component.

Approved by the project owner on 18 Dec 2026 (direction B of the v3 review, after two earlier
directions were rejected: v2 was too pale and generic, "Night and linen" did not follow the visual
identity and had too little pink). Mockups: `/mnt/project-files/design/v3-alternatives/` in the
project files.

## Design skills for Claude Code

`.claude/skills/` holds two third-party skills (`ui-ux-pro-max`, `design-system`, MIT) that give
Claude Code general UX, accessibility and token guidance. This file wins over them: their
palettes, font pairings, style presets and Tailwind/React advice do not apply to HERworld. See
`.claude/skills/README.md`.

## Principles
- **The identity colours, used with confidence.** Wine, raspberry and blush from the logo and the
  team's Instagram are real colour fields (hero, featured blocks, key sections), not small accents.
  The site still has its own layouts, so it does not look like a copy of the Instagram slides.
- **Editorial, not template.** Large serif headings, square corners, rules and numbered lists instead
  of rounded cards everywhere, no decorative icons. Every section changes background so the page has
  a rhythm (white, wine, blush, raspberry).
- **White base, pink as accent (owner's decision, 25 Dec 2026).** The page is pure white (#FFFFFF).
  The very light baby pink is never a page or panel colour: it appears only as small accents
  (hover and selected states, tags, progress, highlighted words). The dark pink (wine) and
  raspberry bands and the blush strip stay as colour fields.
- **Clarity first.** The audience has mixed digital literacy and reads in Armenian, Russian or English:
  18px base text, short lines, one main action per screen, 48px+ tap targets, no text in images.
- **Pixel art only for the practice world and a learner's own pages (the town, areas and courses).** The pixel learner and block grids stand for the Minecraft
  practice. They appear where practice is meant, not as general decoration.
- **No em dashes** in interface text, content or documentation (owner's rule). Use commas, colons,
  parentheses or separate sentences.

## Logo
- Official file: "Full logo transparent.png" from the team (25 Dec 2026, same design as the earlier
  `LOGO.png` with a shaded 3D globe; it replaces it). Cropped to its edges and exported to
  `static/img/herworld-logo-640.(webp|png)` (640x439) and `herworld-logo-320.webp` (320x220),
  transparent background. The certificate (page and PDF) and the team guides use the 640 PNG.
- Header: 58px high (48px on small screens). Footer: straight on the dark footer, no tile
  (owner's choice, 18 Dec 2026, knowing the script "world" is faint there). Never recolour, stretch or put it on a busy background.
- `favicon-48.png` (transparent) and `apple-touch-icon.png` (180px, white background, because iOS
  shows transparent icons on black) show the whole logo fitted in a square.
- The older "HerWorld" script logo in the 4-page deck is **not** used.

## Colours
| Token | Hex | Use |
|---|---|---|
| `--paper` | #FFFFFF | page background, pure white (was "petal" #F7F0F2 until 25 Dec 2026) |
| `--white` | #FFFFFF | content sections, reading surfaces, forms |
| `--wine` | #750A38 | identity: hero, primary buttons, large numbers, wine bands (10:1 on paper) |
| `--wine-2` | #520A27 | hover and pressed wine |
| `--rose` | #B83B68 | raspberry from the logo: progress, featured blocks, focus ring (4.8:1 on paper) |
| `--rose-100` | #F3C4D8 | blush from the logo: large colour fields, labels on wine (7.4:1 with wine) |
| `--rose-50` | #FFFFFF | former light-pink panel colour, now white so panels sit on the page with their lines |
| `--tint` | #FBEFF4 | lightest pink: hover and selected states only |
| `--ink` | #17121A | text, footer |
| `--muted` | #4F4650 | secondary text (8:1 on paper) |
| `--leaf`, `--alert` | #1E6A4F, #A3341F | success and error states only, always with words |

Legacy aliases (`--apricot`, `--blush`, `--plum`, `--berry`...) point to these tokens so older
markup keeps working. Do not use them in new code.

## Typography
- Headings: **Tinos**, a free font drawn to the shapes and metrics of Times New Roman (the owner
  asked for Times New Roman; the real font cannot be served on a website under its licence and is
  missing on Android). Large headings (h1, h2, big numbers) use the regular weight with tight
  spacing (-0.03em); small headings (h3, topic titles) use the bold. Italic marks emphasis in wine.
  Armenian headings use **Noto Serif Armenian** (400 and 700).
- Text and buttons: **Commissioner** (400, 600, 700). Armenian text uses **Noto Sans Armenian**.
- Families are combined per script with `unicode-range` (`HW Display`, `HW Text`), so each language
  gets a matching font without extra markup. All fonts are self-hosted under the SIL Open Font
  License (licence files in `static/fonts/`).
- Certificates given before 31 Dec 2026 (PDF) use the "Engraved" style chosen by the
  project owner on 21 Dec 2026: all Tinos (Noto Serif Armenian for Armenian), title in spaced
  capitals, the name large in wine italic over a thin raspberry line, the sentence in italic.
  Armenian has no italic, so Armenian names stay upright (never browser-slanted).
- Certificate: the team's own design of 31 Dec 2026, colours included (#FFECFF paper, #B7869C border,
  #661235 text). Jost and Noto Sans Armenian, the Armenian name slanted as in the design. These colours and Jost are for
  this certificate only; its card on My certificate shows the same colours with the site's text font.
- Scale: body 18px / 1.6; h1 42 to 70px; h2 32 to 48px; h3 22px.
- Labels (`.kicker`): 0.8rem capitals in a 1.5px bordered box, in wine (blush on wine fields).

## Header
Two menus (simplified 21 Dec 2026). Visitors: Welcome, Learn, Help, About, plus Log in and Join.
Learners: Home, Help, About, plus an account menu (initial in a wine square + first name: My account,
My certificate, Log out). The current item comes from the `nav_section` template tag (by URL name).
Phones and tablets (< 1024px): logo + one "Menu" button. Desktop: logo row with account / log in /
language, then the main sections below it, with the current one in an ink block. Armenian labels are
about twice as long as English ones: check every header change in Armenian at 1024 to 1536px.
When `style.css` or a script changes, bump `ASSETS_VERSION` in `core/assets.py` (development has no hashed
file names, so browsers otherwise keep the old file). A new file in the head also goes in `ASSETS` there.

## Components (class names)
- Layout: `.wrap`, `.section`, `.section-tight`, `.band` (white strip), `.dark` (wine band),
  `.section-head` (label + heading + aside), `.layout-main-side` (content + 360px sticky sidebar).
- Pixel scene: `.scene-panel` (raspberry with a block grid) with `.woman`, `.float`, `.block`,
  `.speech`, `.ground`; partial `templates/learning/_scene.html`. Decorative, `aria-hidden`.
- Lists and blocks: `.topics` / `.topic` (numbered rows on white, two columns on desktop), `.tiles` /
  `.tile` (columns under a coloured top rule: wine, raspberry, blush), `.panel` (`rose` = blush field,
  `wine`, `apricot` = white with a raspberry rule), `.card` (white with a wine top rule).
- Learning: `.journey` (5 steps with large numbers, states `done` / `active`), `.lesson-card`
  (`.lesson-head`, `.lesson-body`, `.lesson-foot`), `.outline` (topic outline), `.practice-card`
  (raspberry).
- Figures: `.stats` / `.stat` (large survey numbers). Wine numbers and ink labels on light
  backgrounds (About page); white numbers and blush labels inside a `.dark` wine band.
- The people behind HERworld (About): `.crew` rows on wine, `.portrait` (a raspberry or blush square slides out from behind
  the photo on scroll, still with reduced motion), `.who`, `.does`.
- Buttons: `.btn` (ink outline), `.btn.primary` (wine), `.btn.light` (white, for wine fields),
  `.btn.small`, `.btn.danger`, `.text-link` (underlined in raspberry). No rounded corners.
- Forms: `.field`, `.form-card`. Feedback: `.notice`, `.messages`, `.badge`.
- Brief message: `messages.info(..., extra_tags="brief")` shows a small note at the bottom of the screen that
  leaves after 5 seconds (waits under the pointer; CSS only). Only for messages that need no action, such as
  "You are logged out": people who read slowly must be able to finish the others.

## Pixel art
- 16×16 icons in `static/img/icons/` and the learner character `static/img/pixel-woman.svg` are
  original artwork generated from text grids. Use them with `class="px"` so they stay crisp
  (`image-rendering: pixelated`). Decorative uses have `alt=""`.
- No emoji in the interface: emoji render differently on every phone and look generic.

## Accessibility checks
Every text/background pair above meets WCAG AA. Focus ring: 3px raspberry outline (blush on wine
and on the footer). Animations stop under `prefers-reduced-motion`. Check every page at 390px
(iPhone 13), 1024px and 1366px, in Armenian as well as English.

## The cherry tree: Log in and Join only (owner's correction, 31 Dec 2026)
The cherry tree, blossoms, buds and petals belong to **Log in, Join and "Registration opens soon"** and to no other page.
From 30 to 31 Dec 2026 the motif was also on the learner's Home, the welcome page, the questionnaire, quiz results, the
certificate page and the account; the owner rejected that. Do not extend one motif to every page: each page gets an idea
that comes from its own content, shown to the owner first. Test: `test_cherry_tree_is_only_on_log_in_and_join`.
- **Layout** (`templates/accounts/_auth_base.html`): wine field with the tree on the left, form on white on the right; from
  1200px one branch reaches over the white side and always stops before the form. Below 900px the tree is a band above the
  form. Between the two pages only the form changes places (`hx-swap="... transition:true"`, `view-transition-name`).
- **Join** is one page in three parts (`.part`): account, goals, privacy. The bud beside each title
  (`accounts/_flower.html`) opens when the part is filled in. It never blocks the form.
- **Movement rules, for every page:** text being read never moves; nothing crosses a form; movement can be stopped (button
  in the corner of the tree, remembered on the device); with `prefers-reduced-motion` everything is finished and still.
- **Files:** `static/img/tree/tree-back|main|front.svg` (original drawings, about 60 KB compressed together),
  `static/js/living-tree.js` (petals, stop button, buds; no library), "Log in and Join" in `style.css`.

## Lessons and Help (31 Dec 2026)
- **Lesson text** (`rich` in `core/templatetags/herworld.py`): an Armenian sentence to say or show is large, with its
  translation below (`.say`); numbered lines are steps along a line that colours in as she reads (`.walk`, `pages.js`).
  Both come from the text the team types, see team-guides/ADMIN_HOW_TO.md.
- **Help** (`templates/guides/list.html`): the emergency numbers stay in view (on phones the site header scrolls away
  instead). One question, "What do you need?", and only the chosen part shows. Organisations are ruled lines with the
  phone number large. Without JavaScript the whole list shows and the answers are links into it.

## The town (learner's Home and area pages, 31 Dec 2026)
Direction "The walk", chosen by the owner; five houses and four picture boxes after the owner's comments on the first
version, approved as a clickable demo. Only on a learner's pages; any other page is shown to the owner first.

- **Same site first.** Header, fonts, buttons, the wine band and the blush strip are those of the welcome page. Variety
  comes from the drawings of Armenia, not from another palette (owner: "It looks like the website and the user's page
  are 2 different things").
- **Five houses:** one for each learning area (tiled roof, terrace, office with an aerial, dome) and one for the certificate.
  One window is one course: dark, dim when started, bright when finished. On the certificate house one window is one area.
  The same is always written under the house. More than 12 courses: the windows show the share.
- **Four boxes** under the street lead to the same area pages. A course appears only inside its area.
- **Area page** (`/my-path/<area>/`): a landscape of Armenia beside the name, a strip with what is left, then the courses,
  the one she is in the middle of first and large. The two columns are offset, and corners are cut in two pixel steps
  (`--stepped`), so the page is softer than a grid of boxes.
- **Drawings, not photographs:** Yerevan with Ararat, hills near Dilijan, Lake Sevan, the Ararat valley
  (`scripts/draw_places.py`), always named under the courses. Each course has its own picture in `static/img/courses/`,
  named after its web address and listed in `learning/pictures.py`; a course without one shows an open book.
- **Movement:** she walks to the house that is chosen (1.7 seconds at most; a second click skips it), wine opens from the
  door and the page follows. On arrival she walks once from the house she visited last. A window that changed lights up
  once. Nothing loops. With reduced motion or without JavaScript every house is a plain link.
- One pixel of the drawings is `--px`: 4px on a wide screen, 3px elsewhere. On a phone the street scrolls sideways.
- Files: `learning/town.py`, `learning/pictures.py`, `templates/learning/_town.html`, `_building.html`, `area.html`,
  `static/js/town.js`, "The town" in `style.css`; the walking figure and the mountain come from `scripts/draw_town.py`.

## The walk (welcome page, owner's choice of 31 Dec 2026)
The band at the top of the welcome page is one day in the town. Scrolling walks her from her house (morning) to a library,
an office, a cafe with a mentor, the certificate, and the square in the evening, where the other women are.
- **Two versions of the same page.** By default the six stops are texts beside still pictures: that is what reduced motion,
  no JavaScript and a phone held sideways (under 540px high) show. A media query in "The walk" of `style.css` turns them
  into a stage that stays on the screen. `static/js/walk.js` only reads the scroll position.
- **Text never moves while it is read:** it fades in once she has arrived and stands on plain sky, never on a house.
- On phones her house stands just under the first text, however long the language makes it.
- Houses open with the scroll and close again. The squares at the bottom go to a stop; "Skip the walk" passes it.
- Drawings: `scripts/draw_walk.py` writes `static/img/walk/` (about 35 KB in all). `GAP` and `FIRST` there match `--gap`
  in the CSS and `GAP` in the script.

## Practice world motion
The pixel scene (`.scene-panel`, practice cards) has small loops: the woman bobs
in two pixel steps, blocks hop, sparkles twinkle, a pixel cloud drifts, the "Բարև" bubble pops in and
out. Steps timing keeps it pixel-like; only transform and opacity animate. Everything stops under
`prefers-reduced-motion: reduce`. The scene is decorative (`aria-hidden`).

## Emails (approved 30 Dec 2026)
All emails extend `templates/emails/base.html`: white page, header picture (logo and blossom branch) over a 2px wine
line, serif greeting, 18px text, one main element in wine (the code or one button).
- Email apps drop stylesheets and web fonts: use tables, inline styles, Times New Roman and Arial.
- Nothing important in the picture. With pictures blocked, "HERworld" appears instead and the email stays complete.
- The header picture has a white background, so the logo stays readable if the app turns the email dark.
- Keep the `.txt` version of each email in step with the `.html` one.

## Colour boundaries (owner's rule, 18 Dec 2026)
Wherever two colours meet: two light colours (white, blush) get a dark line in wine;
two dark colours (wine, raspberry, ink) get a light line in blush; light against dark needs no line.
The header ends with a 2px wine line. White bands on the white page are the same colour, so they
have no line; white panels keep their wine lines. The rules are in the "Colour boundaries" block near the end of
`style.css`; every new component must follow them.

## Home page (approved 18 Dec 2026, new message and pathways 25 Dec 2026)
For visitors only (learners are redirected to My path). Order: wine hero with
the practice world; blush strip of three facts; "Everything you get, for free" (sticky
call to join beside a numbered list); learning pathways as a numbered list on raspberry;
certificate and privacy side by side; ink "Ready for a new start?" band above the footer.
Styles: the "Home page" block in `style.css` (classes `home-*`). Headings that emphasise a word
carry `<em>` inside the translated string, so each language places it correctly. The title is three
sentences, one per line; in English each fits on one line from 900px, Armenian and Russian may wrap.
The survey figures ("What women told us") left this page on 30 Dec 2026 at the owner's request; they are on About.
