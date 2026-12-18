# Design system

The website's visual identity. Code: `static/css/style.css` (tokens at the top), pixel art in
`static/img/`. Keep this file in sync when you change a colour, a font or a shared component.

## Principles
- **Its own identity.** The site shares the wine and rose of the official logo with the team's
  Instagram, but it is not a copy of the Instagram slides: calm paper background, white surfaces,
  an apricot accent and small pixel-art details. (Owner's request, 18 Dec 2026.)
- **Clarity first.** The audience has mixed digital literacy and reads in Armenian, Russian or English:
  18px base text, short lines, one main action per screen, 48px+ tap targets, no text in images.
- **Minecraft, quietly.** Pixel icons, a pixel learner character, block-grid backgrounds and the 3px
  "block base" under primary buttons echo Minecraft Education without turning the site into a game.

## Logo
- Official file: `LOGO.png` from the team (globe, blocky "HER", script "world"). Exported to
  `static/img/herworld-logo-640.(webp|png)` and `herworld-logo-320.webp` (transparent background).
- Header: 60px high (52px on small screens). Footer: on a paper-coloured tile, because the logo is
  not legible on the dark footer. Never recolour, stretch or put it on a busy background.
- `favicon-48.png` and `apple-touch-icon.png` are crops of the globe.
- The older "HerWorld" script logo in the 4-page deck is **not** used.

## Colours
| Token | Hex | Use |
|---|---|---|
| `--paper` | #FAF7F4 | page background |
| `--white` | #FFFFFF | cards, forms, bands |
| `--ink` | #2B1B24 | text (14:1 on paper), footer and dark bands |
| `--muted` | #6B5B63 | secondary text (6:1 on paper) |
| `--wine` | #750A38 | primary buttons, links, progress (shared with the logo/Instagram) |
| `--rose` | #C23B6E | kickers and small accents only (4.6:1 on white) |
| `--rose-50` / `--rose-100` | #FBEAF1 / #F6D3E2 | soft panels, pixel scene background |
| `--apricot` | #F2A65A | accent marks, focus ring, kickers on dark; **never text on light backgrounds** |
| `--apricot-50` | #FDF1E4 | certificate panel, notices |
| `--leaf`, `--alert` | | success and error states only (not brand colours) |

Apricot is a nod to Armenia (the apricot colour of the flag) and gives the site a voice separate
from the Instagram pinks.

## Typography
- Headings: **Lora** (serif, 600); Armenian headings fall back to **Noto Serif Armenian**.
- Text and buttons: **Manrope** (400/600/800); Armenian text uses **Noto Sans Armenian**.
- Both families are combined per script with `unicode-range` (`HW Display`, `HW Text`), so each
  language gets a matching font without extra markup. All fonts are self-hosted under the SIL Open
  Font License (licence files in `static/fonts/`).
- Kickers: 0.8rem, uppercase, 800, letter-spaced, preceded by an 8px square (the site's mark).

## Header
Phones and tablets (< 1024px): logo + one "Menu" button. Desktop: logo row with log in / join / language,
then a second row with the five main sections. Armenian labels are about twice as long as English ones,
so never put everything on one row again. When `style.css` changes, bump `?v=` on its link in
`templates/base.html` (development has no hashed file names, so browsers otherwise keep the old file).

## Components (class names)
- Layout: `.wrap`, `.section`, `.section-tight`, `.band` (white strip), `.dark` (ink band),
  `.section-head` (kicker + heading + aside), `.layout-main-side` (content + 360px sticky sidebar).
- Pixel scene: `.scene-panel` with `.woman`, `.float` (white icon tiles), `.block`, `.speech`,
  `.ground` — partial `templates/learning/_scene.html`. Decorative, `aria-hidden`.
- Cards: `.topic` (numbered cards: topics, guides), `.tile` (icon + text links), `.panel` (`rose`,
  `apricot`, `wine`), `.card`, `.icon-box`.
- Learning: `.journey` (5 steps with states `done` / `active`), `.lesson-card` (`.lesson-head`,
  `.lesson-body`, `.lesson-foot`), `.outline` (topic outline in the sidebar), `.practice-card`.
- Buttons: `.btn`, `.btn.primary`, `.btn.light`, `.btn.small`, `.btn.ghost`, `.btn.danger`,
  `.text-link`. Forms: `.field`, `.form-card`. Feedback: `.notice`, `.messages`, `.badge`.

## Pixel art
- 16×16 icons in `static/img/icons/` (learn, practise, connect, navigate, thrive, guide, home,
  certificate, privacy, heart, sparkle, user, key, phone, path) and the learner character
  `static/img/pixel-woman.svg` are original artwork generated from text grids. Use them with
  `class="px"` so they stay crisp (`image-rendering: pixelated`). Decorative uses have `alt=""`.
- No emoji in the interface: emoji render differently on every phone and made the old site look generic.

## Accessibility checks
Colour pairs above meet WCAG AA for their use. Focus ring: 3px apricot outline. Animations (floating
tiles) stop under `prefers-reduced-motion`. Every page was checked at 390px (iPhone 13) and 1366px.
