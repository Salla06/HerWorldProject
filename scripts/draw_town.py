"""Draw the pixel pictures of the town on the learner's Home (static/img/town/).

    python scripts/draw_town.py

The buildings are not here: they depend on the topics and are drawn by learning/town.py.
Change the letters below to change the drawing; each letter is one pixel of that colour.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "static" / "img" / "town"
# The colours of static/img/pixel-woman.svg, so both drawings are the same person.
INK = {"a": "#3B2230", "b": "#5A3647", "c": "#E9B48F", "d": "#2B1B24", "e": "#E58A9E",
       "f": "#B5486A", "g": "#D39670", "h": "#750A38", "i": "#9A1D52"}

HEAD = """
.....aaaaaaaa.......
...aaaaaaaaaaaa.....
..aaaaaaaaaaaaaa....
..aaabbaaaaaaaaaa...
.aaaaabbaaacccccc...
.aaaaaaaaacccccccc..
.aaaaaaaaccccccccc..
.aaaaaaacccccccdcc..
.aaaaaaacccccccdccc.
.aaaaaaaccccceecccc.
.aaaaaaacccccccccc..
.aaaaaaaccccccccff..
.aaaaaaagccccccccc..
.aaaaaaaagccccccc...
.aaaaaaahggccc......
.aaaaaahhhhhhhh.....
.aaaaahhhhhhhhhh....
..aaaahhhiihhhhh....
""".split()
STRIDE = HEAD + """
...aahhhhiihhhhh....
....hhhhhhiihhhh....
....hhhhhhhiihhh....
....hhhhhhhhiccc....
....hhhhhhhhhcch....
....hhhhhhhhhhhh....
.....aaaaaaaaaa.....
....aaaaa.aaaaa.....
...aaaa....aaaaa....
..aaaa.......aaaa...
..dddd.......ddddd..
""".split()
PASS = HEAD + """
...aahhhiihhhhhh....
....hhhhiihhhhhh....
....hhhhiihhhhhh....
....hhhhcchhhhhh....
....hhhhcchhhhhh....
....hhhhhhhhhhhh....
.....aaaaaaaaaa.....
......aaaaaaa.......
......aaaaaaa.......
......aaaaaa........
......ddddddd.......
""".split()


def rects(rows, left=0):
    """One rect for each run of the same colour."""
    out = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            end = x
            while end < len(row) and row[end] == row[x]:
                end += 1
            if row[x] != ".":
                out.append(f'<rect x="{x + left}" y="{y}" width="{end - x}" height="1" fill="{INK[row[x]]}"/>')
            x = end
    return "".join(out)


def save(name, width, height, body):
    (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width * 4}" '
                            f'height="{height * 4}" shape-rendering="crispEdges">{body}</svg>\n', encoding="utf-8")


def columns(heights, colour, base):
    return "".join(f'<rect x="{x}" y="{base - h}" width="1" height="{h}" fill="{colour}"/>' for x, h in enumerate(heights) if h > 0)


def mountain():
    """Two peaks on the horizon, as seen from Yerevan on a clear evening."""
    width, base = 260, 62
    high = [round(max(0, 58 - abs(x - 100) * .62, 38 - abs(x - 188) * .56)) for x in range(width)]
    snow = [max(0, h - 38 + (x // 3 * 7 % 6)) if x < 150 else max(0, h - 28 + (x // 3 * 5 % 5)) for x, h in enumerate(high)]
    body = columns(high, "#C77596", base)
    body += "".join(f'<rect x="{x}" y="{base - high[x]}" width="1" height="{min(s, high[x])}" fill="#F8DCE6"/>' for x, s in enumerate(snow) if s > 0)
    save("mountain.svg", width, base, body)


def skyline():
    """Far roofs, repeated along the street."""
    blocks = [(9, 16), (7, 11), (12, 20), (5, 9), (10, 14), (8, 23), (11, 12), (6, 17), (9, 10), (13, 18), (7, 13), (13, 9)]
    heights = [h for w, h in blocks for _ in range(w)]
    save("skyline.svg", len(heights), 24, columns(heights, "#A84C73", 24))


OUT.mkdir(parents=True, exist_ok=True)
save("woman-walking.svg", 40, 29, rects(STRIDE) + rects(PASS, 20))
mountain()
skyline()
