"""The learner's Home drawn as a town: every topic is a building, and the pixel woman walks between them.

Only appearance is decided here. Progress comes from progress.py and locks from access.py. The team can
add topics, so nothing is placed by hand: a building is made from the topic itself (docs/DESIGN.md, "The town").

    one floor        one activity
    lit floor        a finished activity
    open, lit door   she can go in
    dark building    locked
"""
LOCKED, READY, STARTED, DONE = "locked", "ready", "started", "done"
SEEN_KEY = "home_town"  # session: what her town looked like, and where she stood, the last time she saw it

# Everything below is in pixels of the drawing; style.css decides how large one of them is (--px).
MOST_FLOORS = 6
FLOOR, GROUND = 9, 16
WIDTHS = [36, 44, 40, 46, 38]

# How a pathway looks, by its code in Track.Category. The four learning areas agreed on 31 Dec 2026 are ready
# beside today's codes, so the street keeps its shapes whichever list the site uses.
STYLES = {
    "everyday": "house", "practical": "house",
    "digital": "aerial",
    "career": "office", "economic": "office",
    "entrepreneurship": "shop",
    "social": "terrace",
    "personal": "dome", "empowerment": "dome",
}
# Sign above the door: a house, a phone, a briefcase, a shop, a speech bubble, a heart.
SIGNS = {
    "house": ["...x...", "..xxx..", ".xxxxx.", "xxxxxxx", ".xx.xx.", ".xx.xx."],
    "aerial": [".xxxxx.", ".x...x.", ".x...x.", ".x...x.", ".xxxxx.", ".xx.xx."],
    "office": ["..xxx..", "..x.x..", "xxxxxxx", "xxx.xxx", "xxxxxxx", "xxxxxxx"],
    "shop": ["xxxxxxx", "x.x.x.x", "xxxxxxx", ".x...x.", ".x...x.", ".xxxxx."],
    "terrace": [".xxxxx.", "xxxxxxx", "x.x.x.x", "xxxxxxx", ".xxxxx.", ".xx...."],
    "dome": [".xx.xx.", "xxxxxxx", "xxxxxxx", ".xxxxx.", "..xxx..", "...x..."],
}
PLAIN_SIGN = ["xxxxxxx", "x.....x", "x.xxx.x", "x.....x", "x.xxx.x", "xxxxxxx"]  # a page, for a pathway added later


def _roof(style, width, number):
    """Parts of the roof as (x, height above the walls, width, height, class)."""
    middle = width // 2
    if style == "house":
        return [(i * 3 - 2, (i + 1) * 2, width + 4 - i * 6, 2, "roof") for i in range(5)]
    if style == "aerial":
        x = width - 12
        return [(-1, 3, width + 2, 3, "roof"), (x, 14, 1, 11, "roof"), (x - 3, 13, 7, 1, "roof"), (x - 2, 10, 5, 1, "roof")]
    if style == "office":  # with a cornice
        tops = [
            [(middle - 7, 8, 14, 4, "roof")],
            [(middle - 10, 6, 20, 2, "roof"), (middle - 6, 9, 12, 3, "trim"), (middle - 7, 11, 14, 2, "roof")],
            [(4, 10, 5, 6, "roof"), (12, 7, 5, 3, "roof"), (width - 11, 7, 7, 3, "trim")],
        ]
        return [(-2, 2, width + 4, 2, "roof"), (0, 4, width, 2, "trim")] + tops[number % 3]
    if style == "shop":  # with a parapet
        return [(-1, 2, width + 2, 2, "roof")] + [(x, 5, 4, 3, "roof") for x in range(0, width - 3, 8)]
    if style == "terrace":  # flat, with a railing
        return [(-1, 2, width + 2, 2, "roof"), (0, 7, width, 1, "roof")] + [(x, 6, 1, 4, "roof") for x in range(1, width, 5)]
    return [(-1, 2, width + 2, 2, "roof"), (6, 5, width - 12, 3, "roof"), (11, 8, width - 22, 3, "roof"), (middle, 12, 1, 4, "roof")]


def _lit_floors(done, total, floors):
    if floors == total:
        return done
    # A long topic: one floor lights with the first activity, and one stays dark until the last.
    return floors if done >= total else min(floors - 1, max(1, round(floors * done / total))) if done else 0


def building(category, number, state, done, total, before=None):
    """The rectangles of one building. `before`: how many activities were done when she last saw it."""
    style = STYLES.get(category)
    width = WIDTHS[number % len(WIDTHS)]
    floors = max(1, min(MOST_FLOORS, total))
    lit = _lit_floors(done, total, floors)
    was_lit = lit if before is None else min(lit, _lit_floors(min(before, total), total, floors))
    top = 15  # room for the highest roof
    height = top + floors * FLOOR + GROUND
    parts = [(x, top - up, w, h, kind) for x, up, w, h, kind in _roof(style, width, number)]
    parts += [(0, top, width, height - top, "wall"), (width - 3, top, 3, height - top, "shade")]
    count = (width - 5) // 9
    margin = (width - 3 - count * 9 + 3) // 2
    for floor in range(floors):  # from the street up
        y = height - GROUND - (floor + 1) * FLOOR
        parts.append((0, y + FLOOR - 1, width, 1, "trim"))
        kind = "window" if floor >= lit else "window lit" if floor < was_lit else "window lit new"
        parts += [(margin + i * 9, y + 1, 6, 6, kind) for i in range(count)]
        parts += [(margin + i * 9 + 3, y + 1, 1, 6, "frame") for i in range(count)]
    street = height - GROUND
    door = width - 16
    parts += [(door - 1, street + 3, 10, 13, "trim"), (door, street + 4, 8, 12, "door")]
    if state == LOCKED:
        parts += [(door, street + 9, 8, 2, "trim"), (door + 3, street + 8, 3, 4, "sign")]
    parts.append((3, street + 3, 11, 10, "sign"))
    parts += [(5 + x, street + 5 + y, 1, 1, "glyph") for y, row in enumerate(SIGNS.get(style, PLAIN_SIGN))
              for x, dot in enumerate(row) if dot == "x"]
    if state == DONE:  # a flag on the roof
        parts += [(4, 0, 1, top, "roof"), (5, 1, 8, 5, "flag")]
    return _drawing(width, height, parts)


def hall(done, total):
    """The last building of the street: the certificate. One tall window for each activity that counts."""
    count = max(1, min(6, total))
    lit = _lit_floors(min(done, total), max(1, total), count) if total else 0
    width, top, height = max(48, count * 11 + 8), 16, 66
    parts = [(i * 4, top - 2 - i * 2, width - i * 8, 2, "roof") for i in range(6)]
    parts += [(0, top, width, height - top, "wall"), (0, top, width, 3, "trim"), (0, height - 3, width, 3, "trim")]
    left = (width - count * 11 + 4) // 2
    for i in range(count):
        x = left + i * 11
        kind = "window lit" if i < lit else "window"
        parts += [(x + 1, top + 7, 5, 1, kind), (x, top + 8, 7, 14, kind), (x + 3, top + 8, 1, 14, "frame")]
    parts += [(width // 2 - 7, height - 19, 14, 16, "trim"), (width // 2 - 5, height - 17, 10, 14, "door")]
    return _drawing(width, height, parts)


def _drawing(width, height, parts):
    return {"width": width + 4, "height": height, "rects": [
        {"x": x + 2, "y": y, "w": w, "h": h, "kind": kind} for x, y, w, h, kind in parts]}


def build(pathways, seen):
    """Add to every row its state, its building and what changed since `seen` (None the first time).

    Returns what to remember for next time. `change` is "opened" when a lock has gone and "grew" when she
    finished something: the page plays that change once.
    """
    before = (seen or {}).get("topics", {})
    now = {}
    for pathway in pathways:
        pathway["style"] = STYLES.get(pathway["category"], "plain")
        for row in pathway["tracks"]:
            done, total, locked = row["done"], row["total"], bool(row["lock"])
            row["state"] = LOCKED if locked else DONE if total and done >= total else STARTED if done else READY
            key = str(row["track"].pk)
            now[key] = [done, locked]
            was = before.get(key)
            row["change"] = ("" if was is None else "opened" if was[1] and not locked
                             else "grew" if done > was[0] else "")
            row["building"] = building(pathway["category"], row["number"], row["state"], done, total,
                                       was[0] if was else None)
    return now
