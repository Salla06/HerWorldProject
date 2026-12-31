"""Draw the scenes of the walk on the welcome page (static/img/walk/).

    python scripts/draw_walk.py

One pixel of these files is one pixel of the drawings; `--px` in style.css decides how large it is shown.

    far.png, roofs.png     Mount Ararat and the rooftops behind the street
    street.png             trees, lamps, benches, and the evening square with the other women
    home.png, cottage.png  her house (computers), a lower one (phones)
    front-N.png            the front of a house, whose two halves open: 1 learn, 2 practise, 3 mentor, 4 certificate
    inside-N.png           what is behind it, with the roof
    scene-N.png            the same six scenes as still pictures, without movement or JavaScript
"""
import math
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "static" / "img" / "walk"
STOPS, GAP, FIRST = 6, 270, 120  # GAP and FIRST are also in style.css (.day): keep them the same
HOUSE = (104, 80)
SKIES = [  # morning to evening, the same colours as .day-sky in style.css
    ["#F3C4D8", "#F6D0DA", "#F9DDDD", "#FBE8E0", "#FDF1E6"], ["#BFE0E6", "#CDE7E8", "#DCEEEA", "#EAF4EC", "#F6F8EC"],
    ["#FBE6B4", "#FCEBC4", "#FDF0D3", "#FEF5E2", "#FFF9EE"], ["#F9CFA0", "#FAD8AF", "#FBE0C0", "#FCE8D0", "#FDF0E0"],
    ["#F2AFA6", "#F5BEB0", "#F8CDBC", "#FADBCA", "#FCE8DA"], ["#5C0A2E", "#750A38", "#8C1D49", "#A52F5B", "#C2527A"]]
STYLE = [("#F3C4D8", "#DFA5BE", "#750A38"), ("#E08E62", "#C6744A", "#6E2A1E"), ("#6B4A78", "#573A63", "#2E1A38"),
         ("#FFF3E4", "#E9D2BC", "#3F7560"), ("#B83B68", "#9C2C56", "#520A27")]  # wall, shade, roof
HEART = [".xx.xx.", "xxxxxxx", "xxxxxxx", ".xxxxx.", "..xxx..", "...x..."]

_seed = 7


def rnd():
    global _seed
    _seed = _seed * 16807 % 2147483647
    return _seed / 2147483647


def pick(items):
    return items[int(rnd() * len(items))]


def rgba(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


class Canvas:
    def __init__(self, w, h):
        self.image = Image.new("RGBA", (w, h))

    def __call__(self, x, y, w, h, colour):
        x, y, w, h = (math.floor(v + .5) for v in (x, y, w, h))
        self.image.paste(rgba(colour), (x, y, x + w, y + h))

    def put(self, image, x, y, flip=False):
        image = image.transpose(Image.FLIP_LEFT_RIGHT) if flip else image
        layer = Image.new("RGBA", self.image.size)
        layer.paste(image, (x, y))
        self.image = Image.alpha_composite(self.image, layer)

    def save(self, name):
        self.image.save(OUT / f"{name}.png", optimize=True)


def person(**colours):
    """The woman of static/img/pixel-woman.svg, with other colours for the people she meets."""
    names = {"hair": "#3B2230", "shine": "#5A3647", "skin": "#E9B48F", "neck": "#D39670", "top": "#750A38", "arm": "#9A1D52"}
    swap = {names[k]: v for k, v in colours.items()}
    r = Canvas(20, 29)
    for tag in re.findall(r"<rect[^>]+>", (ROOT / "static/img/pixel-woman.svg").read_text()):
        a = dict(re.findall(r'(\w+)="([^"]+)"', tag))
        r(*(int(a[k]) for k in ("x", "y", "width", "height")), swap.get(a["fill"], a["fill"]))
    return r.image


HER = person()
OFFICER = person(hair="#7A4A2C", shine="#94603C", top="#3E5C76", arm="#547792")
MENTOR = person(hair="#8C8088", shine="#A89CA4", top="#3F7560", arm="#5A9079")
LEARNER = person(hair="#8F4426", shine="#AB5B38", top="#D99A3D", arm="#E8B25C")
FRIEND = person(hair="#1E1518", shine="#38282D", skin="#A8704A", neck="#8C5836", top="#6B4A78", arm="#87639A")


def far():
    r = Canvas(520, 70)
    for x in range(520):
        big = 60 * (1 - min(1, abs(x - 250) / 150) ** .8)
        small = 34 * (1 - min(1, abs(x - 372) / 74) ** .85)
        h = max(big, small, 7 + 3 * math.sin(x * .05)) + 1.3 * math.sin(x * .55)
        left = big >= small
        lit = x < (250 if left else 372) + 3 * math.sin(x * .8)
        snow = (36 if left else 23) + 4 * math.sin(x * .5) + 2 * math.sin(x * .21)
        r(x, 70 - h, 1, h, "#A8AFC4" if lit else "#8F97B2")
        if h > snow and max(big, small) > 12:
            r(x, 70 - h, 1, h - snow, "#FFFFFF" if lit else "#DDE1EC")
    return r


def roofs():
    r, x = Canvas(900, 44), 0
    while x < 900:
        w, h = 16 + int(rnd() * 20), 12 + int(rnd() * 22)
        r(x, 44 - h, w, h, pick(["#D9A58C", "#E3B79B", "#CF9684", "#DDAF9F", "#C98D86"]))
        r(x - 1, 43 - h, w + 2, 2, "#A86A62")
        for a in range(x + 3, x + w - 3, 6):
            for b in range(48 - h, 41, 8):
                r(a, b, 3, 4, "#FFE3A1" if rnd() < .4 else "#A86A62")
        x += w + (int(rnd() * 5) if rnd() < .3 else 0)
    return r


def tree(r, x, s=1.6):
    r(x - 1, 80 - 6 * s, 2, 6 * s, "#6B4632")
    r(x - 4 * s, 80 - 13 * s, 8 * s, 8 * s, "#5E8F5A")
    r(x - 3 * s, 80 - 15 * s, 6 * s, 11 * s, "#5E8F5A")
    r(x - 3 * s, 80 - 14 * s, 3 * s, 4 * s, "#7FAE72")
    r(x + s, 80 - 8 * s, 3 * s, 2 * s, "#47754A")


def street():
    """6 pixels lower than the houses, so that the women of the last scene stand on the pavement."""
    r = Canvas(FIRST * 2 + GAP * (STOPS - 1) + 200, 86)
    for i in range(STOPS):
        x = FIRST + GAP * i
        if i:
            tree(r, x - 140), tree(r, x - 64)
        if i == 5:
            break
        for a, b, w, h, c in [(64, 46, 2, 34, "#3B2230"), (60, 44, 10, 2, "#3B2230"), (61, 46, 8, 5, "#FFE9AE")]:  # a lamp
            r(x + a, b, w, h, c)
        if i % 2 == 0:  # a bench, once with a cat
            for a, b, w, h, c in [(104, 68, 24, 2, "#8A5236"), (104, 63, 24, 2, "#8A5236"), (106, 70, 2, 10, "#3B2230"), (124, 70, 2, 10, "#3B2230")]:
                r(x + a, b, w, h, c)
        if i == 2:
            for a, b, w, h, c in [(110, 61, 8, 7, "#3B2230"), (116, 58, 6, 5, "#3B2230"), (116, 57, 1, 1, "#3B2230"), (121, 57, 1, 1, "#3B2230"), (120, 60, 1, 1, "#FFD27D"), (107, 60, 3, 2, "#3B2230")]:
                r(x + a, b, w, h, c)
        if i % 2:  # a drinking fountain, as in the streets of Yerevan
            for a, b, w, h, c in [(106, 64, 12, 16, "#C6A48F"), (104, 61, 16, 3, "#A98672"), (111, 55, 2, 6, "#8FB7C4"), (113, 55, 3, 1, "#BFE0E6")]:
                r(x + a, b, w, h, c)
        for a in range(0, 30, 3):  # flowers
            r(x + 162 + a, 74, 3, 6, "#5E8F5A" if a % 2 else "#4E7F4F")
            r(x + 163 + a, 72 + a % 2, 1, 2, ["#FFD27D", "#FFFFFF", "#B83B68"][a // 3 % 3])
    x = FIRST + GAP * 5
    for a, h, wall, dark in [(-58, 34, "#6B4A78", "#2E1A38"), (-24, 46, "#E08E62", "#6E2A1E"), (22, 38, "#B83B68", "#520A27")]:
        w = 46 if h > 40 else 36
        r(x + a, 80 - h, w, h, wall)
        r(x + a - 2, 78 - h, w + 4, 3, dark)
        for p in range(x + a + 5, x + a + w - 6, 10):
            for q in range(84 - h, 70, 12):
                r(p - 1, q - 1, 8, 9, dark)
                r(p, q, 6, 7, "#FFE9AE")
    r(x - 72, 24, 2, 56, "#2E1A38")
    for a in range(-70, 112, 2):  # lights over the square
        y = 26 + 9 * abs(math.sin((a + 70) / 60 * math.pi))
        r(x + a, y, 2, 1, "#2E1A38")
        if a % 10 == 0:
            r(x + a - 1, y + 1, 3, 3, "#FFD27D")
    for who, a in [(FRIEND, -44), (LEARNER, -22), (MENTOR, 24)]:
        r.put(who, x + a - 10, 57)
    return r


def roof(r, i):
    c = STYLE[i][2]
    if i == 0:
        for k in range(5):
            r(k * 4, 22 - k * 3, 104 - k * 8, 3, c)
        r(76, 3, 8, 9, c)
    if i == 1:
        for k in range(6):
            r(k * 6, 22 - k * 3, 104 - k * 12, 3, c)
    if i == 2:
        for part in [(0, 21, 104, 4, c), (14, 11, 30, 10, STYLE[i][1]), (12, 9, 34, 2, c), (80, 1, 1, 20, c), (75, 4, 11, 1, c), (77, 8, 7, 1, c)]:
            r(*part)
    if i == 3:
        r(0, 21, 104, 4, c), r(4, 12, 96, 1, c)
        for x in range(5, 100, 8):
            r(x, 12, 1, 9, c)
        for x in (12, 34, 62, 84):
            r(x, 15, 9, 6, "#5E8F5A"), r(x + 2, 12, 5, 4, "#7FAE72")
    if i == 4:
        for part in [(0, 21, 104, 4), (22, 15, 60, 6), (30, 10, 44, 5), (38, 6, 28, 4), (51, 0, 2, 7)]:
            r(*part, c)


def door(r, c):
    r(42, 54, 20, 26, c), r(44, 56, 16, 24, "#FFD27D"), r(56, 67, 2, 2, c)


def front(i):
    r, (wall, shade, dark) = Canvas(*HOUSE), STYLE[i]
    r(4, 25, 96, 55, wall), r(94, 25, 6, 55, shade), r(4, 76, 96, 4, shade)

    def window(x, y, lit=False):
        r(x - 1, y - 1, 14, 16, dark), r(x, y, 12, 14, "#FFE9AE" if lit else "#8FB7C4")
        r(x + 5, y, 2, 14, dark), r(x - 2, y + 15, 16, 2, shade)
    if i == 0:
        window(14, 31), window(75, 31), window(14, 55, True), window(75, 55)
        for part in [(44, 30, 16, 18, dark), (45, 31, 14, 17, "#8FB7C4"), (51, 31, 2, 17, dark), (38, 46, 28, 2, dark)]:
            r(*part)
        for x in range(38, 66, 3):
            r(x, 41, 1, 6, dark)
        for part in [(38, 40, 28, 1, dark), (40, 37, 7, 4, "#5E8F5A"), (56, 37, 7, 4, "#5E8F5A"), (41, 36, 2, 1, "#FFD27D"), (58, 36, 2, 1, "#FFFFFF")]:
            r(*part)
    else:
        for x in (10, 80):
            window(x, 32, i > 2), window(x, 55, i > 2)
        window(33, 32, i > 2), window(58, 32, i > 2)
        if i == 3:
            r(28, 50, 48, 3, "#B83B68")
            for x in range(28, 76, 8):
                r(x, 53, 4, 3, "#FFFFFF"), r(x + 4, 53, 4, 3, "#B83B68")
    door(r, dark)
    return r


def home():
    r = front(0)
    roof(r, 0)
    return r


def cottage():
    r, (wall, shade, dark) = Canvas(*HOUSE), STYLE[0]
    for n in range(5):
        r(12 + n * 4, 45 - n * 3, 80 - n * 8, 3, dark)
    r(66, 30, 7, 10, dark), r(16, 48, 72, 32, wall), r(82, 48, 6, 32, shade), r(16, 76, 72, 4, shade)
    for x, lit in ((21, True), (67, False)):
        for part in [(x - 1, 54, 14, 14, dark), (x, 55, 12, 12, "#FFE9AE" if lit else "#8FB7C4"), (x + 5, 55, 2, 12, dark), (x - 2, 68, 16, 2, shade),
                     (x, 65, 12, 3, "#5E8F5A"), (x + 2, 64, 2, 1, "#FFD27D"), (x + 8, 64, 2, 1, "#FFFFFF")]:
            r(*part)
    door(r, dark)
    return r


def inside(i):
    r, (_, shade, c) = Canvas(*HOUSE), STYLE[i]
    r(4, 24, 96, 56, ["", "#FFF1DC", "#DCEBE8", "#F8DFC2", "#FBE6EC"][i])
    r(4, 24, 96, 2, c), r(4, 24, 2, 56, c), r(98, 24, 2, 56, c)
    r(6, 75, 92, 5, ["", "#C98F63", "#A9B8B8", "#B97A52", "#D9A2B4"][i]), r(6, 74, 92, 1, shade)
    if i == 1:  # a library
        r(9, 30, 27, 45, "#8A5236")
        for y in range(4):
            r(11, 32 + y * 11, 23, 9, "#5E3524")
            a = 11
            while a < 32:
                w, h = 2 + int(rnd() * 2), 5 + int(rnd() * 4)
                r(a, 41 + y * 11 - h, w, h, pick(["#B83B68", "#F3C4D8", "#5E9AA8", "#FFD27D", "#750A38", "#FFFFFF", "#7FAE72"]))
                a += w
        for part in [(42, 31, 24, 15, "#6E2A1E"), (43, 32, 22, 13, "#A9D2DA"), (49, 37, 8, 8, "#8F97B2"), (51, 34, 4, 3, "#FFFFFF"), (50, 36, 6, 1, "#FFFFFF"), (43, 42, 22, 3, "#7FAE72"),
                     (68, 60, 28, 3, "#8A5236"), (70, 63, 3, 12, "#6E3F29"), (91, 63, 3, 12, "#6E3F29"), (75, 48, 16, 11, "#3B2230"), (76, 49, 14, 9, "#FFFFFF"), (78, 51, 10, 1, "#B83B68"),
                     (78, 53, 8, 1, "#C9B3BC"), (78, 55, 9, 1, "#C9B3BC"), (73, 59, 20, 1, "#5A3647"), (80, 24, 1, 8, c), (76, 32, 9, 4, "#FFD27D")]:
            r(*part)
    if i == 2:  # an office, with a number to wait for
        r(10, 30, 20, 12, "#2E1A38"), r(12, 32, 16, 8, "#4B345A")
        for x, y, w, h in [(14, 34, 1, 5), (17, 34, 3, 1), (19, 35, 1, 1), (17, 36, 3, 1), (17, 37, 1, 1), (17, 38, 3, 1)]:
            r(x, y, w, h, "#FFD27D")
        for a in (10, 22):
            r(a, 56, 9, 10, "#B83B68"), r(a, 65, 9, 3, "#9C2C56"), r(a + 1, 68, 1, 7, "#2E1A38"), r(a + 7, 68, 1, 7, "#2E1A38")
        r(36, 31, 11, 11, "#2E1A38"), r(37, 32, 9, 9, "#FFFFFF"), r(41, 33, 1, 4, "#2E1A38"), r(41, 36, 3, 1, "#2E1A38")
        r.put(OFFICER, 74, 37, flip=True)
        for part in [(66, 58, 32, 3, "#4B2F3C"), (68, 61, 30, 14, "#8D6A9B"), (70, 63, 26, 10, "#7A5788"), (69, 55, 8, 3, "#FFFFFF"), (70, 56, 5, 1, "#B83B68"), (91, 50, 6, 8, "#3B2230")]:
            r(*part)
    if i == 3:  # a cafe
        for part in [(9, 30, 24, 22, c), (10, 31, 22, 20, "#F7B98F"), (20, 31, 2, 20, c), (10, 45, 22, 6, "#C98D86"), (13, 41, 6, 5, "#C98D86"), (24, 39, 5, 7, "#C98D86"),
                     (11, 70, 7, 5, "#B5583C"), (10, 69, 9, 2, "#8F412B"), (12, 62, 2, 7, "#4E7F4F"), (15, 60, 2, 9, "#5E8F5A"), (10, 64, 3, 2, "#5E8F5A"), (16, 63, 4, 2, "#4E7F4F"), (36, 31, 14, 12, "#FFFFFF")]:
            r(*part)
        for y, row in enumerate(HEART):
            for a, dot in enumerate(row):
                if dot == "x":
                    r(39 + a, 34 + y, 1, 1, "#B83B68")
        r.put(MENTOR, 76, 41, flip=True)
        for part in [(66, 62, 32, 3, "#8A5236"), (80, 65, 4, 10, "#6E3F29"), (74, 74, 16, 1, "#6E3F29"), (69, 58, 5, 4, "#FFFFFF"), (74, 59, 1, 2, "#FFFFFF"), (89, 58, 5, 4, "#FFFFFF"), (77, 61, 9, 1, "#FFFFFF"), (78, 60, 7, 1, "#F3C4D8")]:
            r(*part)
    if i == 4:  # the certificate on the wall
        for a in range(6, 90, 8):
            r(a, 27, 8, 1, c), r(a + 1, 28, 6, 2, pick(["#FFD27D", "#B83B68", "#5E9AA8"])), r(a + 2, 30, 4, 1, "#FFFFFF")
        for part in [(34, 33, 36, 14, "#8A5236"), (35, 34, 34, 12, "#FFFFFF"), (44, 36, 16, 1, "#750A38"), (40, 39, 24, 1, "#D9A2B4"), (42, 41, 20, 1, "#D9A2B4"),
                     (61, 41, 4, 4, "#FFB84D"), (62, 45, 1, 2, "#B83B68"), (64, 45, 1, 2, "#B83B68")]:
            r(*part)
        r.put(LEARNER, 12, 46), r.put(MENTOR, 72, 46, flip=True)
    roof(r, i)
    return r


def scene(i, house, behind, before):
    r = Canvas(132, 96)
    for n, colour in enumerate(SKIES[i]):
        r(0, n * 20, 132, 20, colour)
    mountain = behind.image.crop((120, 0, 252, 70))
    mountain.putalpha(mountain.getchannel("A").point(lambda a: a * (35 if i == 5 else 80) // 100))
    r.put(mountain, 0, 20)
    r(0, 86, 132, 10, "#EBCBB4"), r(0, 86, 132, 2, "#FFFFFF")
    x = FIRST + GAP * i - 66
    r.put(before.image.crop((x, 0, x + 132, 86)), 0, 6)
    if house:
        r.put(house.image, 14, 6)
    r.put(HER, 56, 63)
    r.image = r.image.convert("RGB").resize((132 * 4, 96 * 4), Image.NEAREST)
    return r


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    behind, before = far(), street()
    behind.save("far"), roofs().save("roofs"), before.save("street"), cottage().save("cottage")
    houses = [home()] + [inside(i) for i in range(1, 5)] + [None]
    houses[0].save("home")
    for i in range(1, 5):
        front(i).save(f"front-{i}"), houses[i].save(f"inside-{i}")
    for i, house in enumerate(houses):
        scene(i, house, behind, before).save(f"scene-{i}")
