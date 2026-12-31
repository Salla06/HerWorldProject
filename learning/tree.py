"""The learner's Home drawn as a tree: where each topic sits, and how its blossom looks.

Only appearance is decided here. Progress comes from progress.py and locks from access.py.
A bud is something not done yet, an open flower is something done (docs/DESIGN.md, "The living tree").
"""
from .models import Activity, Track

# Where topics sit on static/img/tree/home-tree.svg (1200 x 700), in the order they are listed. A topic
# without a place left is shown under the tree, so the team can add topics without a new drawing.
PLACES = {
    Track.Category.PRACTICAL: [(322, 385), (312, 170), (180, 520)],
    Track.Category.SOCIAL: [(578, 165)],
    Track.Category.EMPOWERMENT: [(112, 268)],
    Track.Category.ECONOMIC: [(872, 576), (738, 335), (822, 142), (920, 378), (1010, 160), (1106, 318), (1118, 520)],
}

LOCKED, READY, STARTED, DONE = "locked", "ready", "started", "done"
SEEN_KEY = "home_tree"  # session: what her tree looked like the last time she saw it

TONES = ["#FBE3EC", "#F8D3E1", "#F3C4D8", "#FFF4F8", "#EDAFC9"]
STRONG_TONES = ["#F3C4D8", "#EDAFC9", "#F8D3E1", "#E596B6", "#F3C4D8"]  # for blossoms on a white page
SPOTS = [(0, 0), (-20, -9), (17, -15), (-9, -27), (22, 10), (-24, 14), (4, 23), (-36, -18), (36, -4), (10, -36), (-10, 34)]


def _flower(x, y, size, symbol, colour, order):
    return {"symbol": symbol, "colour": colour, "order": order,
            "transform": f"translate({x} {y}) rotate({(x * 13 + y * 7) % 72}) scale({size / 10})"}


def _blossom(state, done, total):
    """The flowers of one topic: open ones for the share she has finished, buds for the rest."""
    if state == LOCKED:
        return [_flower(x, y, 22, "bud", "#7A1F43", i) for i, (x, y) in enumerate([(0, 0), (-15, -9), (13, -13)])]
    count = len(SPOTS) if state == DONE else 8
    # At least one flower opens with the first activity, and one bud stays until the last.
    opened = count if state == DONE else min(count - 1, max(1, round(count * done / total))) if done else 0
    return [_flower(x, y, 15 - i % 3 if i < opened else 19, "flower" if i < opened else "bud", TONES[i % 5], i)
            for i, (x, y) in enumerate(SPOTS[:count])]


def growing_blossoms(steps):
    """The branch on the welcome page: one cluster per step, from a first flower to full bloom."""
    most = len(SPOTS)
    clusters = []
    for step in range(1, steps + 1):
        count = 4 + round((most - 4) * (step - 1) / max(1, steps - 1))
        opened = max(1, round(count * step / steps))
        clusters.append([_flower(x, y, 16 - i % 3 if i < opened else 19, "flower" if i < opened else "bud", STRONG_TONES[i % 5], i)
                         for i, (x, y) in enumerate(SPOTS[:count])])
    return clusters


def grow(pathways, seen):
    """Add to every row its place, state, blossom and what changed since `seen` (None the first time).

    Returns what to remember for next time. `change` is "opened" when a lock has gone, "grew" when she
    finished something: the page plays that change once.
    """
    now = {}
    for pathway in pathways:
        places = PLACES.get(pathway["category"], [])
        for i, row in enumerate(pathway["tracks"]):
            done, total, locked = row["done"], row["total"], bool(row["lock"])
            row["state"] = (LOCKED if locked else DONE if total and done == total else STARTED if done else READY)
            row["place"] = places[i] if i < len(places) else None
            row["blossom"] = _blossom(row["state"], done, total)
            key = str(row["track"].pk)
            now[key] = [done, locked]
            before = (seen or {}).get(key)
            row["change"] = ("" if before is None else "opened" if before[1] and not locked
                             else "grew" if done > before[0] else "")
    return now


def progress_blossom(done, total):
    """One cluster for a longer course: it opens little by little."""
    return _blossom(DONE if total and done >= total else STARTED if done else READY, done, total)


def petals(score, total):
    """A pressed flower: one petal per question, `right` for those answered on the first try."""
    size = 4 if total <= 6 else 3.2 if total <= 10 else round(32 / total, 2)
    return [{"right": i < score, "transform": f"rotate({360 / total * i:.1f}) scale({size})"} for i in range(total)]


def quiz_flowers(user):
    """One pressed flower per finished quiz: a petal for each question, coloured if right on the first try."""
    attempts = (user.attempts.filter(activity__kind=Activity.Kind.QUIZ, activity__is_published=True,
                                     activity__track__is_published=True, completed_at__isnull=False, total__gt=0)
                .select_related("activity").order_by("completed_at", "id"))
    return [{"attempt": a, "petals": petals(a.score, a.total)} for a in attempts]
