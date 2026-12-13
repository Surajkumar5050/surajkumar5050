"""Characters and small props, drawn into a sparse buffer and auto-outlined."""
import math

from pixlib import hexc

C = {k: hexc(v) for k, v in {
    "ol": "#1e1626",
    "g0": "#23442a", "g1": "#2f5f35", "g2": "#3f7b3c", "g3": "#56a044", "g4": "#79c15a", "g5": "#a4da72",
    "d0": "#6b4428", "d1": "#8c5b33", "d2": "#ad7845", "d3": "#c8995d", "d4": "#dfba7f",
    "st0": "#45465a", "st1": "#676a80", "st2": "#8f93a6", "st3": "#b8bccb", "st4": "#e0e2ec",
    "w0": "#173465", "w1": "#22549c", "w2": "#3275c0", "w3": "#5ca3df", "w4": "#a8dbf4", "w5": "#e9f8ff",
    "k0": "#3a2418", "k1": "#5a3822", "k2": "#7c4f2f", "k3": "#a26c3e", "k4": "#c78f57", "k5": "#e2b47c",
    "sand": "#e4c78e", "sand2": "#c9a76b",
    "cream": "#f3e7c9", "cream2": "#d8c69e", "white": "#faf8f2",
    "red": "#cf443d", "red2": "#8d2a2f", "orange": "#ec8a3a", "orange2": "#b9592a",
    "yellow": "#f6d24c", "yellow2": "#d6a12e", "gold": "#f1b62c", "gold2": "#b17d1b",
    "pink": "#f290b3", "pink2": "#c85b87", "purple": "#7c5cc9", "purple2": "#4e3a8e", "purple3": "#a88dea",
    "teal": "#3cb5a6", "teal2": "#25806f", "cyan": "#74f0ff", "cyan2": "#38b8d8",
    "lime": "#9ef07b", "green": "#3fbf5a", "green2": "#23863c",
    "skin": "#f0c39c", "skin2": "#cc9470", "hair": "#2a1c1c", "hair2": "#463030",
    "navy": "#30497c", "navy2": "#22325a", "navy3": "#4a68a6",
    "jeans": "#3d5f9c", "jeans2": "#2b4475", "shoe": "#2b1e1a",
    "tgblue": "#2ea6df", "dcblue": "#5b6af0", "slack": "#d9416f", "mtx": "#e8e8e8",
    "termg": "#45d36b", "brown": "#6d4a2f",
    "glass": "#9fd6ee", "glass2": "#5c96bf", "lit": "#ffe59b", "lit2": "#f3b850",
    "fire1": "#fff0a0", "fire2": "#ffc23a", "fire3": "#f2702a", "fire4": "#c83a24",
    "black": "#1a1622", "black2": "#2c2638", "black3": "#433a55",
}.items()}


class Spr:
    """Sparse sprite buffer; coordinates relative to an anchor."""

    def __init__(self):
        self.p = {}

    def px(self, x, y, c):
        self.p[(int(x), int(y))] = c

    def rect(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.p[(xx, yy)] = c

    def hl(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                    self.p[(xx, yy)] = c

    def outline(self, c=None):
        c = c or C["ol"]
        add = {}
        for (x, y) in self.p:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q not in self.p:
                    add[q] = c
        self.p.update(add)
        return self

    def flip(self):
        s = Spr()
        for (x, y), c in self.p.items():
            s.p[(-x, y)] = c
        return s

    def blit(self, cv, x, y):
        for (dx, dy), c in self.p.items():
            cv.px(x + dx, y + dy, c)


def shadow(cv, x, y, rx, shade):
    """Soft dithered shadow ellipse on the ground under a character."""
    for yy in range(y - 1, y + 2):
        for xx in range(x - rx, x + rx + 1):
            if ((xx - x) / (rx + 0.5)) ** 2 + ((yy - y) / 1.6) ** 2 <= 1.0:
                col = cv.get(xx, yy)
                if col is not None and col in shade:
                    cv.px(xx, yy, shade[col])


def person(facing="down", step=0, shirt=("navy", "navy2", "orange"), hair="hair", pants=("jeans", "jeans2"),
           cap=None, carry=None, sitting=False):
    """A 10x17 villager. Anchor = feet centre (0,0). step in {0,1,2,3}."""
    s = Spr()
    sh, sh2, acc = (C[k] for k in shirt)
    pj, pj2 = (C[k] for k in pants)
    hr = C[hair]
    sk, sk2 = C["skin"], C["skin2"]
    bob = 1 if step in (1, 3) else 0
    lift_l = step == 1
    lift_r = step == 3
    top = -16 + bob
    if not sitting:
        # legs
        if facing in ("down", "up"):
            s.rect(-3, -5, 2, 4 - (1 if lift_l else 0), pj)
            s.rect(1, -5, 2, 4 - (1 if lift_r else 0), pj)
            s.px(-2, -5, pj2)
            s.px(1, -5, pj2)
            s.rect(-3, -1 - (1 if lift_l else 0), 2, 1, C["shoe"])
            s.rect(1, -1 - (1 if lift_r else 0), 2, 1, C["shoe"])
        else:
            a = {0: 0, 1: -1, 2: 0, 3: 1}[step]
            s.rect(-2 + a, -5, 2, 4, pj)
            s.rect(0 - a, -5, 2, 4, pj2)
            s.rect(-2 + a, -1, 3, 1, C["shoe"])
            s.rect(0 - a, -1, 3, 1, C["shoe"])
    # torso
    ty = top + 7
    if facing in ("down", "up"):
        s.rect(-4, ty, 8, 5, sh)
        s.rect(-4, ty + 4, 8, 1, sh2)
        if facing == "down":
            s.px(-1, ty, acc)
            s.px(0, ty, acc)
            s.px(-1, ty + 1, acc)
            s.px(0, ty + 1, acc)
        # arms
        sw = {0: 0, 1: 1, 2: 0, 3: -1}[step]
        s.rect(-5, ty + 1, 1, 3 + (1 if sw > 0 else 0), sh2)
        s.rect(4, ty + 1, 1, 3 + (1 if sw < 0 else 0), sh2)
        s.px(-5, ty + 4 + (1 if sw > 0 else 0), sk2)
        s.px(4, ty + 4 + (1 if sw < 0 else 0), sk2)
    else:
        s.rect(-3, ty, 6, 5, sh)
        s.rect(-3, ty + 4, 6, 1, sh2)
        sw = {0: 0, 1: 1, 2: 0, 3: -1}[step]
        s.rect(0 + sw, ty + 1, 2, 3, sh2)
        s.px(0 + sw, ty + 4, sk2)
        s.px(1 + sw, ty + 4, sk2)
    # head
    hy = top
    s.rect(-4, hy + 1, 8, 6, sk)
    s.rect(-3, hy, 6, 1, hr)
    s.rect(-4, hy + 1, 8, 2, hr)
    s.px(-3, hy + 7, sk2)
    s.rect(-2, hy + 7, 4, 1, sk2)
    if facing == "down":
        s.px(-4, hy + 3, hr)
        s.px(3, hy + 3, hr)
        s.px(-2, hy + 3, hr)
        s.px(1, hy + 3, hr)
        s.px(-2, hy + 4, C["ol"])
        s.px(1, hy + 4, C["ol"])
        s.px(-3, hy + 5, C["pink"])
        s.px(2, hy + 5, C["pink"])
    elif facing == "up":
        s.rect(-4, hy + 1, 8, 5, hr)
        s.rect(-3, hy + 6, 6, 1, C["hair2"])
    else:  # right
        s.rect(-4, hy + 1, 5, 4, hr)
        s.px(-4, hy + 5, hr)
        s.px(2, hy + 4, C["ol"])
        s.px(4, hy + 4, sk)
        s.px(1, hy + 5, C["pink"])
    if cap == "grad":
        s.rect(-5, hy - 1, 10, 1, C["black2"])
        s.rect(-3, hy, 6, 1, C["black"])
        s.px(4, hy, C["yellow"])
        s.px(4, hy + 1, C["yellow"])
    elif cap == "visor":
        s.rect(-4, hy, 8, 2, C["green2"])
        if facing == "down":
            s.rect(-4, hy + 2, 8, 1, C["green"])
    if carry:
        cc = C[carry]
        s.rect(-2, top - 5, 5, 4, cc)
        s.px(-1, top - 4, C["ol"])
        s.px(1, top - 4, C["ol"])
        s.px(-5, ty - 1, sk2)
        s.px(4, ty - 1, sk2)
    s.outline()
    if facing == "left":
        s = s.flip()
    return s


def person_dir(dx, dy):
    if abs(dx) > abs(dy):
        return "right" if dx > 0 else "left"
    return "down" if dy > 0 else "up"


def budi(t, carry=None):
    """WorkBudi's helper: a round cream robot with a navy visor. Anchor = ground centre."""
    s = Spr()
    hov = -1 if (t // 4) % 2 else 0
    y0 = -12 + hov
    s.ellipse(0, y0 + 5, 5, 5, C["cream"])
    s.rect(-4, y0 + 7, 9, 2, C["cream2"])
    s.rect(-4, y0 + 3, 9, 3, C["navy2"])
    blink = (t % 48) in (20, 21)
    if not blink:
        s.px(-2, y0 + 4, C["cyan"])
        s.px(2, y0 + 4, C["cyan"])
    s.px(0, y0 - 1, C["st2"])
    s.px(0, y0 - 2, C["yellow"])
    s.px(-5, y0 + 7, C["cream2"])
    s.px(5, y0 + 7, C["cream2"])
    if carry:
        s.rect(-3, y0 - 7, 7, 5, C[carry])
        s.rect(-2, y0 - 6, 5, 1, C["ol"])
        s.rect(-2, y0 - 4, 3, 1, C["ol"])
    s.outline()
    return s


def zyron_bot(t):
    s = Spr()
    y0 = -15
    s.rect(-4, y0, 9, 7, C["st3"])
    s.rect(-3, y0 + 2, 7, 3, C["black"])
    eye = C["cyan"] if (t % 24) < 20 else C["cyan2"]
    s.px(-1, y0 + 3, eye)
    s.px(2, y0 + 3, eye)
    s.px(0, y0 - 1, C["st2"])
    s.px(0, y0 - 2, C["yellow"] if (t // 6) % 2 else C["orange"])
    s.rect(-3, y0 + 7, 7, 5, C["purple"])
    s.px(0, y0 + 8, C["yellow"])
    s.px(1, y0 + 9, C["yellow"])
    s.px(0, y0 + 10, C["yellow"])
    s.rect(-5, y0 + 8, 1, 3, C["st2"])
    s.rect(5, y0 + 8, 1, 3, C["st2"])
    s.rect(-2, y0 + 12, 2, 3, C["st1"])
    s.rect(1, y0 + 12, 2, 3, C["st1"])
    s.outline()
    return s


def cat(step, facing="right"):
    """A small black panther, side view, anchor = feet centre."""
    s = Spr()
    k, k2, k3 = C["black"], C["black2"], C["black3"]
    s.rect(-5, -6, 9, 4, k2)
    s.rect(-5, -6, 9, 1, k3)
    s.rect(3, -9, 5, 5, k2)
    s.px(3, -10, k2)
    s.px(7, -10, k2)
    s.px(6, -8, C["yellow"])
    s.px(8, -7, k)
    a = step % 2
    s.rect(-5, -2, 1, 2, k)
    s.rect(-3 + a, -2, 1, 2, k)
    s.rect(1, -2, 1, 2, k)
    s.rect(3 - a, -2, 1, 2, k)
    s.px(-6, -6, k2)
    s.px(-7, -7, k2)
    s.px(-8, -8 + a, k2)
    s.px(-8, -9 + a, k2)
    s.outline()
    if facing == "left":
        s = s.flip()
    return s


def bird(t, col):
    s = Spr()
    c = C[col]
    up = (t // 3) % 2 == 0
    s.rect(-1, -1, 3, 2, c)
    s.px(2, -1, C["orange"])
    if up:
        s.px(-2, -2, c)
        s.px(-3, -3, c)
        s.px(0, -2, c)
        s.px(1, -3, c)
    else:
        s.px(-2, 0, c)
        s.px(-3, 1, c)
        s.px(0, 1, c)
        s.px(1, 1, c)
    s.outline()
    return s


def envelope(kind):
    s = Spr()
    if kind == "mail":
        s.rect(-3, -2, 7, 5, C["white"])
        s.px(-2, -1, C["st2"]); s.px(2, -1, C["st2"])
        s.px(-1, 0, C["st2"]); s.px(1, 0, C["st2"])
        s.px(0, 1, C["red"])
    elif kind == "chat":
        s.rect(-3, -2, 7, 4, C["lime"])
        s.px(-2, 2, C["lime"])
        s.px(-1, 0, C["green2"]); s.px(1, 0, C["green2"]); s.px(3 - 1, 0, C["green2"])
    elif kind == "cal":
        s.rect(-3, -2, 7, 5, C["white"])
        s.rect(-3, -2, 7, 2, C["red"])
        s.px(-1, 1, C["st1"]); s.px(1, 1, C["st1"])
    else:  # note
        s.rect(-3, -2, 6, 6, C["yellow"])
        s.rect(-2, -1, 4, 1, C["yellow2"])
        s.rect(-2, 1, 3, 1, C["yellow2"])
    s.outline()
    return s


ICONS = {
    "mail": ["#######", "##...##", "#.#.#.#", "#..#..#", "#.....#", "#######"],
    "fire": ["...#...", "..##...", "..###..", ".#####.", ".##o##.", "..###.."],
    "bolt": ["....##.", "...##..", "..####.", ".####..", "..##...", ".##...."],
    "check": [".......", "......#", ".....##", "#...##.", "##.##..", ".###..."],
    "coin": [".....#.", "....##.", ".#.#.#.", "#.#..#.", ".....#.", "#######"],
    "cap": ["...#...", ".#####.", "#######", ".#####.", ".#.#...", "...#..."],
    "brain": [".##.##.", "#..#..#", "#.#.#.#", "#..#..#", ".##.##.", "...#..."],
}
ICON_COL = {"mail": "red", "fire": "orange", "bolt": "purple", "check": "green2", "coin": "gold2", "cap": "navy",
            "brain": "teal2"}


def bubble(cv, x, y, icon):
    """Speech bubble whose tail points down to (x, y)."""
    bx, by = x - 6, y - 12
    cv.rect(bx + 1, by, 13, 1, C["ol"])
    cv.rect(bx + 1, by + 9, 13, 1, C["ol"])
    cv.rect(bx, by + 1, 1, 8, C["ol"])
    cv.rect(bx + 14, by + 1, 1, 8, C["ol"])
    cv.rect(bx + 1, by + 1, 13, 8, C["white"])
    cv.px(x - 1, y - 3, C["ol"]); cv.px(x, y - 3, C["white"]); cv.px(x + 1, y - 3, C["ol"])
    cv.px(x, y - 2, C["ol"])
    col = C[ICON_COL[icon]]
    for j, row in enumerate(ICONS[icon]):
        for i, ch in enumerate(row):
            if ch == "#":
                cv.px(bx + 4 + i, by + 2 + j, col)
            elif ch == "o":
                cv.px(bx + 4 + i, by + 2 + j, C["yellow"])
