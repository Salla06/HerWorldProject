"""The learner's Home drawn as a street of five houses: the four learning areas and the certificate.

Only appearance is decided here. Progress comes from progress.py and locks from access.py. The team can add
courses, so the windows are not placed by hand (docs/DESIGN.md, "The town").

    one window        one course of the area (on the last house: one area)
    dim window        a course she has started
    bright window     a finished course
"""
from .models import Track

SEEN_KEY = "home_street"  # session: what the houses looked like, and where she stood, the last time she saw them
CERTIFICATE = "certificate"

# Everything below is in pixels of the drawing; style.css decides how large one of them is (--px) and the colours.
WIDTH, HEIGHT, TOP = 48, 72, 17
MOST_WINDOWS = 12
DARK, STARTED, DONE = "window", "window half", "window lit"

SIGNS = {  # a house, a speech bubble, a briefcase, a heart, a medal
    Track.Category.PRACTICAL: ["...x...", "..xxx..", ".xxxxx.", "xxxxxxx", ".xx.xx.", ".xx.xx."],
    Track.Category.SOCIAL: [".xxxxx.", "xxxxxxx", "x.x.x.x", "xxxxxxx", ".xxxxx.", ".xx...."],
    Track.Category.ECONOMIC: ["..xxx..", "..x.x..", "xxxxxxx", "xxx.xxx", "xxxxxxx", "xxxxxxx"],
    Track.Category.EMPOWERMENT: [".xx.xx.", "xxxxxxx", "xxxxxxx", ".xxxxx.", "..xxx..", "...x..."],
    CERTIFICATE: [".xxxxx.", ".xxxxx.", ".xxxxx.", "..xxx..", "..x.x..", ".x...x."],
}


def _roof(kind):
    """Parts of the roof as (x, height above the walls, width, height, class)."""
    if kind == Track.Category.PRACTICAL:  # tiles
        return [(i * 4, 2 + i * 2, 48 - i * 8, 2, "roof") for i in range(5)]
    if kind == Track.Category.SOCIAL:  # a terrace with plants
        return [(0, 2, 48, 2, "roof"), (2, 8, 44, 1, "roof"), (8, 13, 3, 5, "plant"), (30, 12, 4, 4, "plant")] + [
            (x, 7, 1, 5, "roof") for x in range(3, 47, 5)]
    if kind == Track.Category.ECONOMIC:  # an office with an aerial
        return [(0, 2, 48, 2, "roof"), (6, 7, 14, 5, "shade"), (5, 8, 16, 1, "roof"), (36, 13, 1, 11, "roof"), (32, 12, 9, 1, "roof")]
    if kind == Track.Category.EMPOWERMENT:  # a dome
        return [(0, 2, 48, 2, "roof"), (10, 6, 28, 4, "roof"), (14, 9, 20, 3, "roof"), (18, 11, 12, 2, "roof"), (23, 16, 2, 5, "roof")]
    return [(i * 4, 2 + i * 2, 48 - i * 8, 2, "roof") for i in range(6)]


def _fit(states):
    """With more courses than windows, the windows show the same shares, and the last one waits for the last course."""
    if len(states) <= MOST_WINDOWS:
        return states
    done, started = states.count(DONE), states.count(STARTED)
    lit = MOST_WINDOWS if done == len(states) else min(MOST_WINDOWS - 1, max(done and 1, done * MOST_WINDOWS // len(states)))
    half = min(MOST_WINDOWS - lit, 1 if started else 0)
    return [DONE] * lit + [STARTED] * half + [DARK] * (MOST_WINDOWS - lit - half)


def house(kind, states, before=None):
    """The rectangles of one house. `states` are its windows; those that differ from `before` light up once."""
    parts = [(x, TOP - up, w, h, name) for x, up, w, h, name in _roof(kind)]
    parts += [(2, TOP, 44, HEIGHT - TOP, "wall"), (42, TOP, 4, HEIGHT - TOP, "shade")]
    windows = _fit(states)
    was = _fit(before) if before is not None else windows
    count = len(windows)
    columns = 2 if count in (2, 4) else min(3, count) if count <= 6 else (count + 1) // 2
    rows = -(-count // columns) if count else 0
    width = {1: 12, 2: 10, 3: 8, 4: 7, 5: 5, 6: 5}.get(columns, 0)
    tall = 14 if rows == 1 else 10
    space = (40 - columns * width) // (columns + 1) if columns else 0
    margin = 2 + (40 - columns * width - (columns - 1) * space) // 2 if columns else 0
    for i, state in enumerate(windows):
        x, y = margin + i % columns * (width + space), TOP + 5 + i // columns * 14
        name = state + (" new" if state != DARK and (i >= len(was) or was[i] != state) else "")
        parts += [(x + 1, y, width - 2, 1, name), (x, y + 1, width, tall - 1, name)]
        parts.append((x + width // 2, y, 1, tall, "frame"))
    parts += [(28, 55, 13, 17, "roof"), (30, 57, 9, 15, "door"), (6, 57, 13, 12, "sign")]
    parts += [(9 + x, 60 + y, 1, 1, "glyph") for y, row in enumerate(SIGNS.get(kind, [])) for x, dot in enumerate(row) if dot == "x"]
    return {"width": WIDTH, "height": HEIGHT, "rects": [
        {"x": x, "y": y, "w": w, "h": h, "kind": name} for x, y, w, h, name in parts]}


def _window(row):
    return DONE if row["finished"] else STARTED if row["done"] else DARK


def build(areas, seen):
    """Add its house to every area. Returns (the certificate's house, courses that have just opened, what to remember).

    `areas` come from pathways.areas_with_courses. `seen` is what was remembered last time, None on a first visit:
    a window that has changed since then lights up once, and a course whose lock has gone is announced once.
    """
    before = (seen or {}).get("houses", {})
    was_locked = set((seen or {}).get("locked", []))
    now, opened, locked = {}, [], []
    for area in areas:
        kind = area["category"]
        now[kind] = [_window(row) for row in area["courses"]]
        area["house"] = house(kind, now[kind], before.get(kind))
        for row in area["courses"]:
            pk = row["track"].pk
            if row["lock"]:
                locked.append(pk)
            elif pk in was_locked:
                opened.append(row)
    now[CERTIFICATE] = [DONE if a["counts"] else STARTED if any(r["done"] for r in a["courses"]) else DARK for a in areas]
    return house(CERTIFICATE, now[CERTIFICATE], before.get(CERTIFICATE)), opened, {"houses": now, "locked": locked}
