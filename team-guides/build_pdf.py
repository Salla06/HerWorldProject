"""Build the PDF versions of the team guides from their Markdown source.

The Markdown files in this folder are the source: edit them, then run this script so the PDF
stays identical to the text. The PDF uses the site's own fonts (static/fonts) and logo.

Usage, from the repository root, in the project's virtual environment:

    pip install markdown          # only needed to build the guides, not to run the site
    python team-guides/build_pdf.py

WeasyPrint is already a dependency of the site (certificates), so nothing else is needed.
"""
import re
import sys
from pathlib import Path

import markdown
from weasyprint import HTML

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONTS = (ROOT / "static" / "fonts").as_uri()
LOGO = (ROOT / "static" / "img" / "herworld-logo-640.png").as_uri()

# Guides to build: source Markdown -> PDF of the same name.
GUIDES = ["ADMIN_HOW_TO.md"]

CSS = f"""
@font-face {{ font-family: Tinos; font-weight: 400; src: url({FONTS}/tinos-latin-400-normal.woff2); }}
@font-face {{ font-family: Tinos; font-weight: 700; src: url({FONTS}/tinos-latin-700-normal.woff2); }}
@font-face {{ font-family: Commissioner; font-weight: 400; src: url({FONTS}/commissioner-latin-400-normal.woff2); }}
@font-face {{ font-family: Commissioner; font-weight: 600; src: url({FONTS}/commissioner-latin-600-normal.woff2); }}
@font-face {{ font-family: Commissioner; font-weight: 700; src: url({FONTS}/commissioner-latin-700-normal.woff2); }}

@page {{
  size: A4; margin: 20mm 18mm 20mm 18mm;
  @bottom-left {{ content: "HERworld team guide"; font: 8pt Commissioner; color: #8a6b78; }}
  @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font: 8pt Commissioner; color: #8a6b78; }}
}}
@page :first {{ @bottom-left {{ content: none; }} @bottom-right {{ content: none; }} }}

html {{ font-family: Commissioner, sans-serif; font-size: 10pt; line-height: 1.5; color: #2b1b24; }}
.cover {{ page: first; height: 240mm; display: flex; flex-direction: column; justify-content: center;
          border-left: 6pt solid #750A38; padding-left: 14mm; break-after: page; }}
.cover img {{ width: 52mm; margin-bottom: 14mm; }}
.cover h1 {{ font-family: Tinos, serif; font-size: 34pt; line-height: 1.1; color: #750A38; margin: 0 0 6mm; }}
.cover p {{ font-size: 12pt; max-width: 130mm; margin: 0 0 3mm; }}
.cover .meta {{ font-size: 9pt; color: #6b5560; margin-top: 10mm; }}

body > h1 {{ display: none; }}  /* the title is on the cover */
h2 {{ font-family: Tinos, serif; font-size: 19pt; color: #750A38; margin: 0 0 3mm;
      padding-top: 2mm; border-top: 1.5pt solid #B83B68; break-after: avoid; }}
h2:not(:first-of-type) {{ margin-top: 9mm; }}
h3 {{ font-size: 11pt; font-weight: 700; color: #750A38; margin: 5mm 0 2mm; break-after: avoid; }}
p {{ margin: 0 0 2.6mm; }}
ul, ol {{ margin: 0 0 3mm; padding-left: 6mm; }}
li {{ margin-bottom: 1.2mm; }}
strong {{ font-weight: 700; }}
code {{ font-family: Commissioner, sans-serif; font-weight: 600; background: #F6D3E2;
        color: #5a0a2c; padding: 0 1.2mm; border-radius: 1mm; }}
hr {{ display: none; }}
table {{ width: 100%; border-collapse: collapse; margin: 2mm 0 4mm; font-size: 9pt; break-inside: avoid; }}
th {{ background: #750A38; color: #fff; text-align: left; font-weight: 600; padding: 1.8mm 2.4mm; }}
td {{ padding: 1.8mm 2.4mm; border-bottom: 0.6pt solid #e7d3dc; vertical-align: top; }}
tr:nth-child(even) td {{ background: #fbf2f6; }}
td:first-child {{ width: 32%; }}
figure {{ margin: 3mm 0 5mm; break-inside: avoid; }}
figure img {{ max-width: 100%; max-height: 100mm; border: 0.6pt solid #d9c3cd; }}
figcaption {{ font-size: 8.5pt; color: #6b5560; margin-top: 1.5mm; }}
.intro-note {{ font-size: 9pt; color: #6b5560; }}
"""


def build(md_path: Path) -> Path:
    text = md_path.read_text(encoding="utf-8")
    title_match = re.match(r"#\s+(.+)\n", text)
    title = title_match.group(1) if title_match else md_path.stem
    # First paragraph after the title becomes the cover text; the italic line is the version note.
    parts = text.split("\n---\n", 1)
    head, body = (parts[0], parts[1]) if len(parts) == 2 else ("", text)
    head_lines = [line for line in head.splitlines()[1:] if line.strip()]
    intro = [line for line in head_lines if not line.startswith("*")]
    note = [line.strip("*") for line in head_lines if line.startswith("*")]

    html_body = markdown.markdown(body, extensions=["tables", "sane_lists"])
    # Images on their own line become figures with their alt text as caption.
    html_body = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>',
                       r'<figure><img src="\2" alt="\1"><figcaption>\1</figcaption></figure>', html_body)
    cover = (f'<section class="cover"><img src="{LOGO}" alt="HERworld">'
             f"<h1>{title}</h1>" + "".join(f"<p>{markdown.markdown(p)[3:-4]}</p>" for p in intro)
             + "".join(f'<p class="meta">{n}</p>' for n in note) + "</section>")
    html = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
            f"<style>{CSS}</style></head><body>{cover}{html_body}</body></html>")
    out = md_path.with_suffix(".pdf")
    HTML(string=html, base_url=str(md_path.parent)).write_pdf(out)
    return out


if __name__ == "__main__":
    names = sys.argv[1:] or GUIDES
    for name in names:
        print("Built", build(HERE / name).relative_to(ROOT))
