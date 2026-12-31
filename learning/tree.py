"""The learner's Home drawn as a tree: where each topic sits, and how its blossom looks.

Only appearance is decided here. Progress comes from progress.py and locks from access.py.
A bud is something not done yet, an open flower is something done (docs/DESIGN.md, "The living tree").
"""
import math

from .models import Activity, Track

# Where topics sit on static/img/tree/home-tree.svg (1200 x 700), in the order they are listed. A topic
# without a place left is shown under the tree, so the team can add topics without a new drawing.
PLACES = {
    Track.Category.EVERYDAY: [(322, 385), (312, 170), (180, 520), (112, 268)],
    Track.Category.DIGITAL: [(578, 165)],
    Track.Category.CAREER: [(872, 576), (738, 335), (822, 142), (920, 378), (1010, 160), (1106, 318), (1118, 520)],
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


def survey_flowers(total, figures):
    """The crown on About: one flower per woman who answered, and which of them stand for each figure.

    `figures` are counts such as (39, 34, 42). A flower gets the class "in-1" when it is one of the 39, and
    so on. They are spread over the crown, and say nothing about which woman gave which answers.
    """
    flowers = []
    for i in range(total):
        angle, radius = i * 2.39996, 11.6 * math.sqrt(i + .4)  # golden angle: even spacing without rows
        x, y = round(radius * math.cos(angle) * 1.08, 1), round(radius * math.sin(angle) * .86 - 12, 1)
        chosen = [n for n, count in enumerate(figures, 1) if (i * 20 + n * 7) % total < count]
        flowers.append({"classes": " ".join(f"in-{n}" for n in chosen),
                        "transform": f"translate({x} {y}) rotate({i * 31 % 72}) scale({.98 + i % 4 * .07:.2f})"})
    return flowers


def progress_blossom(done, total):
    """One cluster for a longer course: it opens little by little."""
    return _blossom(DONE if total and done >= total else STARTED if done else READY, done, total)


def petals(score, total):
    """A pressed flower: one petal per question, `right` for those answered on the first try."""
    size = 4 if total <= 6 else 3.2 if total <= 10 else round(32 / total, 2)
    return [{"right": i < score, "transform": f"rotate({360 / total * i:.1f}) scale({size})"} for i in range(total)]


def growing_petals(questions, state):
    """The same flower while she is still in the quiz: a petal opens with every right answer."""
    return [{**p, "open": q.id in state["solved"], "right": state["first"].get(str(q.id))}
            for q, p in zip(questions, petals(0, len(questions)))]


def _twig_y(x):
    """Height of the branch at x, both in percent: a slow wave, so it reads as a branch and not a bar."""
    return 50 + 22 * math.sin(x / 100 * math.tau * 1.4)


TWIG_PATH = "M" + "L".join(f"{x} {_twig_y(x):.1f}" for x in range(0, 101, 2))


def twig(outline):
    """The thin branch above a lesson: one bud per step of the topic, open once that step is done."""
    count = len(outline)
    xs = [round((i + .5) * 100 / count, 2) for i in range(count)]
    here = next((x for x, item in zip(xs, outline) if item["current"]), 0)
    return {"path": TWIG_PATH, "rest": round(100 - here, 2),
            "nodes": [{"x": x, "y": round(_twig_y(x), 1), "done": item["done"], "current": item["current"]}
                      for x, item in zip(xs, outline)]}


def quiz_flowers(user):
    """One pressed flower per finished quiz: a petal for each question, coloured if right on the first try."""
    attempts = (user.attempts.filter(activity__kind=Activity.Kind.QUIZ, activity__is_published=True,
                                     activity__track__is_published=True, completed_at__isnull=False, total__gt=0)
                .select_related("activity").order_by("completed_at", "id"))
    return [{"attempt": a, "petals": petals(a.score, a.total)} for a in attempts]
