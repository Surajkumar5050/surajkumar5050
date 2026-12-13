"""Option B: a side-view street at dusk. Each building is one of Suraj's projects;
lights, smoke, a canal reflection and the people on the street are animated.

    python street.py out.gif [--png prefix]
"""
import math
import random
import sys

import numpy as np
from PIL import Image

from pixlib import Canvas, hexc, save_gif, text_width
from sprites import C, Spr, budi, bird, cat, envelope, person, zyron_bot

W, H = 480, 320
NF = 192
GY = 262          # street level (feet)
WL = 282          # water line of the canal

P = {k: hexc(v) for k, v in {
    # sky / atmosphere
    "s0": "#1c3343", "s1": "#24404f", "s2": "#2f5260", "s3": "#3f6670", "s4": "#557d7f", "s5": "#6f948c",
    "s6": "#8fae9f", "s7": "#b4c9b4",
    "cl0": "#6c8f8a", "cl1": "#88a9a0", "cl2": "#a7c3b6", "cl3": "#c8dccb",
    "mt0": "#5a7f7c", "mt1": "#4a6e6e", "mt2": "#3b5d60",
    # foliage
    "f0": "#122a22", "f1": "#1d3d2b", "f2": "#2a5333", "f3": "#3a6b3c", "f4": "#528745", "f5": "#73a452",
    "f6": "#9cc865",
    "tr0": "#2a1f2c", "tr1": "#3b2b3d", "tr2": "#4f3a4d", "tr3": "#665062",
    "sil0": "#0b1316", "sil1": "#111d22",
    # ground
    "cb0": "#2c2427", "cb1": "#40353a", "cb2": "#574a4c", "cb3": "#6f5f5c", "cb4": "#8a7768",
    "em0": "#1d1b24", "em1": "#2a2733", "em2": "#3a3644", "em3": "#4c4757",
    "wa0": "#0d2630", "wa1": "#123643", "wa2": "#1a4a56",
    # tan stucco
    "tn0": "#4a3127", "tn1": "#6b4a35", "tn2": "#8a6343", "tn3": "#a97d55", "tn4": "#c9a06f", "tn5": "#e2c08c",
    # metal
    "mt_0": "#2d313b", "mt_1": "#454b58", "mt_2": "#626a78", "mt_3": "#8a919e", "mt_4": "#b4bac4",
    # rust / red
    "rs0": "#3f1a1c", "rs1": "#62252a", "rs2": "#8a3330", "rs3": "#b0473a", "rs4": "#d1684a",
    # purple
    "pu0": "#231b38", "pu1": "#372a57", "pu2": "#4f3d7c", "pu3": "#6c58a4", "pu4": "#9480c8",
    # brick + green roof
    "bk0": "#4a2220", "bk1": "#6e3127", "bk2": "#8f4430", "bk3": "#ad5a3c", "mo": "#5b4a46",
    "gr0": "#183428", "gr1": "#22493a", "gr2": "#2f604a", "gr3": "#43805e",
    # cream
    "cr0": "#8c7f6c", "cr1": "#b3a589", "cr2": "#d6c9a6", "cr3": "#eee3c3",
    # glass + light
    "gl0": "#1f3e48", "gl1": "#2f5f6a", "gl2": "#4f8f96", "gl3": "#8cc9c4", "gl4": "#d8f4ee",
    "li0": "#c9782f", "li1": "#f0a548", "li2": "#ffd27a", "li3": "#fff0bf",
    "led": "#ffb02e", "ledd": "#5a3a14", "cy": "#5fe6ff", "cyd": "#1d4f63", "rd": "#ff5560",
    "ol": "#140f17",
}.items()}

LIGHTS = []   # (x, y, radius, (r,g,b), strength)
# theme switches set by live.py (defaults = the dusk look)
TH = {"stars": 1.0, "fireflies": True, "moon": True, "sun": None, "amb": (0.92, 0.96, 1.02), "lscale": 1.0,
      "day": False, "extra_clouds": 0, "umbrella": False, "ticker": None, "water": ("#123643", "#4f8f96"),
      "mix": 0.55}
HOOKS = {"sprites": None, "pixels": None, "sky": None}


def ramp(cv, x, y, w, h, cols, horizontal=False, dither=True):
    """Fill a rect with a stepped gradient, dithering the boundaries."""
    n = len(cols)
    span = w if horizontal else h
    for i in range(span):
        f = i / max(1, span - 1) * (n - 1)
        k = int(f)
        frac = f - k
        for j in range(h if horizontal else w):
            xx, yy = (x + i, y + j) if horizontal else (x + j, y + i)
            c = cols[min(n - 1, k)]
            if dither and k + 1 < n:
                # 4-level ordered dither
                bayer = [[0, 2], [3, 1]][yy % 2][xx % 2] / 4 + 0.125
                if frac > bayer:
                    c = cols[k + 1]
            cv.px(xx, yy, c)


def clumps(cv, cx, cy, rx, ry, n, pal, seed, outline=True, leafy=True, rmin=5, rmax=9):
    """Scalloped foliage mass built from shaded clumps (back to front)."""
    rnd = random.Random(seed)
    cl = []
    for _ in range(n):
        a = rnd.random() * math.tau
        d = math.sqrt(rnd.random())
        x = cx + math.cos(a) * rx * d
        y = cy + math.sin(a) * ry * d
        r = rnd.uniform(rmin, rmax) * (1.15 - 0.3 * d)
        cl.append((y, x, r))
    cl.sort()
    for y, x, r in cl:
        for yy in range(int(y - r) - 1, int(y + r) + 2):
            for xx in range(int(x - r) - 1, int(x + r) + 2):
                dx, dy = xx - x, yy - y
                dd = (dx * dx + dy * dy) / (r * r)
                if dd > 1:
                    continue
                if leafy and dd > 0.62 and rnd.random() < 0.45:
                    continue
                # light from top-left, stepped with a checker dither between tones
                lv = (-dx * 0.55 - dy * 0.85) / r + rnd.uniform(-0.18, 0.18)
                chk = ((xx + yy) % 2) * 0.12
                if dd > 0.72 and (dy > 0 or dx > 0) and outline:
                    c = pal[0]
                elif lv + chk > 0.62:
                    c = pal[4]
                elif lv + chk > 0.22:
                    c = pal[3]
                elif lv + chk > -0.3:
                    c = pal[2]
                else:
                    c = pal[1]
                if leafy and lv > 0.2 and rnd.random() < 0.06:
                    c = pal[5] if len(pal) > 5 else pal[4]
                if leafy and lv < 0 and rnd.random() < 0.05:
                    c = pal[0]
                cv.px(xx, yy, c)


def ivy(cv, x, y, length, seed, flowers=True):
    rnd = random.Random(seed)
    leaf = [P["f2"], P["f3"], P["f4"], P["f5"]]
    for i in range(length):
        cv.px(x, y, P["f1"])
        if i % 2 == 0:
            side = rnd.choice((-1, 1))
            lx, ly = x + side, y
            cv.px(lx, ly, leaf[rnd.randrange(1, 4)])
            cv.px(lx + side, ly, leaf[rnd.randrange(0, 3)])
            cv.px(lx, ly - 1, leaf[3] if rnd.random() < 0.5 else leaf[2])
            if flowers and rnd.random() < 0.08:
                cv.px(lx + side, ly - 1, hexc("#d8434a"))
                cv.px(lx + side, ly, hexc("#ff8f8f"))
        y += 1
        if rnd.random() < 0.3:
            x += rnd.choice((-1, 1))


def drape(cv, x0, x1, y, seed, hang=6):
    """Foliage draped along a ledge with a few strands hanging down."""
    rnd = random.Random(seed)
    for x in range(x0, x1):
        h = rnd.randint(1, 3)
        for j in range(h):
            cv.px(x, y + j - 1, [P["f2"], P["f3"], P["f4"]][rnd.randrange(3)])
        cv.px(x, y - 2, P["f5"] if rnd.random() < 0.5 else P["f4"])
        if rnd.random() < 0.06:
            cv.px(x, y - 2, hexc("#d8434a"))
        if rnd.random() < 0.08:
            ivy(cv, x, y + 1, rnd.randint(3, hang), rnd.randrange(999), flowers=False)


def outline_rect(cv, x, y, w, h, c=None):
    c = c or P["ol"]
    cv.hl(x - 1, y - 1, w + 2, c)
    cv.hl(x - 1, y + h, w + 2, c)
    cv.vl(x - 1, y, h, c)
    cv.vl(x + w, y, h, c)


def stucco(cv, x, y, w, h, base="tn", seed=0, cracks=True):
    rnd = random.Random(seed)
    c = [P[base + str(i)] for i in range(6)] if base == "tn" else None
    cv.rect(x, y, w, h, c[3])
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            r = rnd.random()
            if r < 0.05:
                cv.px(xx, yy, c[2])
            elif r > 0.97:
                cv.px(xx, yy, c[4])
    # weathering near the bottom, light on the left edge
    for yy in range(y + h - 8, y + h):
        for xx in range(x, x + w):
            if (xx + yy) % 2 == 0 and rnd.random() < (yy - (y + h - 8)) / 9:
                cv.px(xx, yy, c[2])
    cv.vl(x, y, h, c[4])
    cv.vl(x + w - 1, y, h, c[1])
    if cracks:
        for _ in range(max(1, w * h // 900)):
            cx, cy = rnd.randrange(x + 3, x + w - 3), rnd.randrange(y + 3, y + h - 6)
            for k in range(rnd.randint(3, 7)):
                cv.px(cx, cy, c[1])
                cx += rnd.choice((-1, 0, 1))
                cy += 1
    outline_rect(cv, x, y, w, h)


def metal_panel(cv, x, y, w, h, bolts=True):
    cv.rect(x, y, w, h, P["mt_2"])
    cv.hl(x, y, w, P["mt_3"])
    cv.vl(x, y, h, P["mt_3"])
    cv.hl(x, y + h - 1, w, P["mt_1"])
    cv.vl(x + w - 1, y, h, P["mt_1"])
    if bolts:
        for (bx, by) in ((x + 1, y + 1), (x + w - 2, y + 1), (x + 1, y + h - 2), (x + w - 2, y + h - 2)):
            cv.px(bx, by, P["mt_4"])
    outline_rect(cv, x, y, w, h)


def vent(cv, x, y, w=10, h=7):
    metal_panel(cv, x, y, w, h, bolts=False)
    for yy in range(y + 1, y + h - 1, 2):
        cv.hl(x + 1, yy, w - 2, P["mt_0"])


def pipe(cv, x, y0, y1, horizontal=False):
    if horizontal:
        cv.hl(y0, x, y1 - y0, P["mt_3"])
        cv.hl(y0, x + 1, y1 - y0, P["mt_1"])
        cv.hl(y0, x - 1, y1 - y0, P["ol"])
        cv.hl(y0, x + 2, y1 - y0, P["ol"])
        return
    cv.vl(x, y0, y1 - y0, P["mt_3"])
    cv.vl(x + 1, y0, y1 - y0, P["mt_1"])
    cv.vl(x - 1, y0, y1 - y0, P["ol"])
    cv.vl(x + 2, y0, y1 - y0, P["ol"])
    for yy in range(y0 + 4, y1, 12):
        cv.rect(x - 1, yy, 4, 2, P["mt_2"])


def win(cv, x, y, w, h, lit=True, kind="rect", seed=0, sill=True, silhouette=None):
    rnd = random.Random(seed)
    if TH["day"] and lit and random.Random(seed * 31 + x).random() < 0.75:
        lit = False
    glass = [P["li0"], P["li1"], P["li2"], P["li3"]] if lit else [P["gl0"], P["gl1"], P["gl2"], P["gl3"]]
    if kind == "arch":
        cv.rect(x - 1, y - 1, w + 2, h + 2, P["ol"])
        cv.rect(x, y, w, h, glass[1])
        r = w / 2
        for yy in range(int(r) + 1):
            for xx in range(w):
                if (xx + 0.5 - r) ** 2 + (yy - r) ** 2 > r * r:
                    cv.px(x + xx, y + yy, None or cv.get(x + xx, y - 3) or P["ol"])
        ramp(cv, x + 1, y + int(r), w - 2, h - int(r) - 1, glass[1:3])
    elif kind == "round":
        r = w / 2
        for yy in range(-1, h + 1):
            for xx in range(-1, w + 1):
                d = ((xx + 0.5 - r) ** 2 + (yy + 0.5 - r) ** 2) ** 0.5
                if d <= r + 1:
                    cv.px(x + xx, y + yy, P["mt_3"] if d > r - 0.2 else (glass[2] if yy < r else glass[1]))
                if r + 0.2 < d <= r + 1.2:
                    cv.px(x + xx, y + yy, P["ol"])
        cv.px(x + int(r) - 2, y + 2, glass[3])
        if lit:
            LIGHTS.append((x + w / 2, y + h / 2, w * 1.4, (255, 200, 120), 0.18))
        return
    else:
        cv.rect(x - 1, y - 1, w + 2, h + 2, P["ol"])
        ramp(cv, x, y, w, h, [glass[2], glass[1]] if lit else [glass[2], glass[1], glass[0]])
    if silhouette and lit:
        sx = x + rnd.randrange(1, max(2, w - 5))
        cv.rect(sx, y + h - 6, 4, 6, P["li0"])
        cv.rect(sx + 1, y + h - 9, 2, 3, P["li0"])
    # mullions
    if w >= 7:
        cv.vl(x + w // 2, y, h, P["tn1"])
    if h >= 8:
        cv.hl(x, y + h // 2, w, P["tn1"])
    cv.px(x, y, glass[3])
    cv.px(x + 1, y, glass[3])
    if sill:
        cv.rect(x - 2, y + h + 1, w + 4, 2, P["cr2"])
        cv.hl(x - 2, y + h + 3, w + 4, P["ol"])
        cv.hl(x - 2, y + h + 1, w + 4, P["cr3"])
    if lit:
        LIGHTS.append((x + w / 2, y + h / 2, max(w, h) * 1.6, (255, 190, 110), 0.22))


def flowerbox(cv, x, y, w, seed):
    rnd = random.Random(seed)
    cv.rect(x, y, w, 3, P["tn1"])
    outline_rect(cv, x, y, w, 3)
    for xx in range(x, x + w):
        cv.px(xx, y - 1, P["f3"] if rnd.random() < 0.6 else P["f4"])
        if rnd.random() < 0.35:
            cv.px(xx, y - 2, rnd.choice([hexc("#e0464f"), hexc("#ff9a6a"), hexc("#f2d04c"), hexc("#f28fb3")]))


def metal_door(cv, x, y, w, h):
    cv.rect(x - 1, y - 1, w + 2, h + 1, P["ol"])
    cv.rect(x, y, w, h, P["mt_2"])
    r = w // 2
    for yy in range(r):
        for xx in range(w):
            if (xx + 0.5 - w / 2) ** 2 + (yy - r) ** 2 > r * r:
                cv.px(x + xx, y + yy, P["ol"])
    cv.rect(x + 2, y + r, w - 4, h - r - 3, P["mt_3"])
    cv.rect(x + 3, y + r + 1, w - 6, h - r - 5, P["mt_2"])
    cv.vl(x + w // 2, y + 2, h - 3, P["mt_1"])
    cv.px(x + w // 2 + 2, y + h // 2 + 2, P["li2"])


def led_sign(cv, x, y, text, col="led", w=None, frame_col="rs3"):
    tw = text_width(text)
    w = w or tw + 8
    cv.rect(x, y, w, 11, hexc("#1b141d"))
    outline_rect(cv, x, y, w, 11)
    cv.hl(x, y, w, P[frame_col])
    cv.hl(x, y + 10, w, P[frame_col])
    cv.vl(x, y, 11, P[frame_col])
    cv.vl(x + w - 1, y, 11, P[frame_col])
    tx = x + (w - tw) // 2
    cv.text(tx, y + 3, text, P["ledd"] if col == "led" else P["cyd"])
    cv.text(tx, y + 3, text, P[col])
    LIGHTS.append((x + w / 2, y + 5, w * 0.9, (255, 170, 60) if col == "led" else (90, 220, 255), 0.25))
    return w


# ------------------------------------------------------------------ scene

def sky(cv):
    ramp(cv, 0, 0, W, 210, [P["s0"], P["s1"], P["s2"], P["s3"], P["s4"], P["s5"], P["s6"]])
    if HOOKS["sky"]:
        HOOKS["sky"](cv)
    # crescent moon
    mx, my, r = 330, 46, 16
    for yy in (range(my - r - 6, my + r + 6) if TH["moon"] else ()):
        for xx in range(mx - r - 6, mx + r + 6):
            d = math.hypot(xx - mx, yy - my)
            d2 = math.hypot(xx - mx - 7, yy - my + 5)
            if d <= r and d2 > r - 1:
                cv.px(xx, yy, P["cl3"] if d < r - 1 else P["cl2"])
            elif r < d <= r + 4 and (xx + yy) % 2 == 0:
                cv.px(xx, yy, P["s3"] if yy < 60 else P["s4"])
    # clouds
    rnd = random.Random(3)
    for (cx, cy, rx, ry, n) in [(120, 124, 90, 10, 40), (220, 100, 60, 7, 22), (420, 116, 80, 9, 34),
                                (40, 86, 50, 6, 16), (310, 142, 90, 7, 30)]:
        clumps(cv, cx, cy, rx, ry, n, [P["cl0"], P["cl0"], P["cl1"], P["cl2"], P["cl3"], P["cl3"]],
               seed=cx + cy, outline=False, leafy=False, rmin=6, rmax=13)
        # flat, darker undersides
        for xx in range(cx - rx - 8, cx + rx + 8):
            for yy in range(cy + ry - 2, cy + ry + 10):
                if cv.get(xx, yy) in (P["cl1"], P["cl2"], P["cl3"]):
                    cv.px(xx, yy, P["cl0"] if yy > cy + ry + 3 else P["cl1"])
    # mountains
    for layer, (base, amp, col, seed) in enumerate([(176, 26, "mt0", 1), (196, 22, "mt1", 2)]):
        rnd = random.Random(seed)
        ph = [rnd.random() * 6 for _ in range(3)]
        for x in range(W):
            hgt = (math.sin(x / 47 + ph[0]) * 0.5 + math.sin(x / 23 + ph[1]) * 0.3 + math.sin(x / 11 + ph[2]) * 0.2)
            top = int(base - amp * (0.5 + 0.5 * hgt))
            cv.vl(x, top, 230 - top, P[col])
            cv.px(x, top, P["s6"] if layer == 0 else P["mt0"])


def big_tree(cv, x, base_y, top_y, spread, seed):
    rnd = random.Random(seed)
    # trunk with roots and a couple of limbs
    for yy in range(top_y + 40, base_y):
        f = (yy - top_y - 40) / max(1, base_y - top_y - 40)
        hw = int(6 + f * f * 10)
        lean = int(math.sin(yy / 17 + seed) * 3)
        for xx in range(x - hw + lean, x + hw + lean):
            c = P["tr1"]
            if xx < x - hw + lean + 3:
                c = P["tr2"]
            if xx > x + hw + lean - 4:
                c = P["tr0"]
            if rnd.random() < 0.05:
                c = P["tr3"]
            cv.px(xx, yy, c)
    for (dx, dy, ln) in ((-1, -1, 30), (1, -1, 34), (-1, -0.5, 22)):
        px_, py = x, top_y + 60
        for k in range(ln):
            for w_ in range(-2, 3):
                cv.px(int(px_) + w_, int(py), P["tr1"] if w_ < 2 else P["tr0"])
            px_ += dx
            py += dy * 0.8
    pal = [P["f0"], P["f1"], P["f2"], P["f3"], P["f4"], P["f5"]]
    for k in range(4):
        clumps(cv, x + rnd.randint(-spread // 2, spread // 2), top_y + 18 + k * 9, spread * 0.6, 26, 70, pal,
               seed=seed * 10 + k, rmin=4, rmax=8)


def ground(cv):
    # cobbled street
    cv.rect(0, GY - 2, W, 12, P["cb2"])
    rnd = random.Random(8)
    for row, yy in enumerate(range(GY - 2, GY + 10, 3)):
        off = (row % 2) * 3
        for xx in range(-off, W, 6):
            c = rnd.choice((P["cb2"], P["cb3"], P["cb3"], P["cb1"]))
            cv.rect(xx, yy, 5, 2, c)
            cv.px(xx, yy, P["cb4"] if c == P["cb3"] else P["cb3"])
    cv.hl(0, GY - 3, W, P["ol"])
    # embankment wall down to the canal
    cv.rect(0, GY + 10, W, WL - GY - 10, P["em2"])
    for row, yy in enumerate(range(GY + 10, WL, 4)):
        off = (row % 2) * 6
        for xx in range(-off, W, 12):
            c = rnd.choice((P["em1"], P["em2"], P["em2"], P["em3"]))
            cv.rect(xx, yy, 11, 3, c)
            cv.hl(xx, yy, 11, P["em3"] if c != P["em3"] else P["cb2"])
    cv.hl(0, GY + 10, W, P["cb4"])
    cv.hl(0, GY + 11, W, P["ol"])
    # moss on the wall
    for x in range(0, W, 3):
        if rnd.random() < 0.4:
            for j in range(rnd.randint(1, 4)):
                cv.px(x, GY + 12 + j, P["f2"] if j else P["f3"])


# ------------------------------------------------------------------ buildings

def spread_stall(cv):
    x0 = 10
    stucco(cv, 16, 200, 58, 62, seed=1)
    cv.rect(13, 196, 64, 4, P["mt_2"]); cv.hl(13, 196, 64, P["mt_3"]); outline_rect(cv, 13, 196, 64, 4)
    led_sign(cv, 18, 182, "SPREAD BOT", w=54)
    cv.vl(24, 193, 3, P["mt_1"]); cv.vl(64, 193, 3, P["mt_1"])
    vent(cv, 22, 204, 12, 8)
    win(cv, 50, 205, 16, 11, lit=True, seed=2, sill=False)
    # awning
    for xx in range(10, 80):
        stripe = ((xx - 10) // 6) % 2 == 0
        for yy in range(220, 232):
            slope = (yy - 220)
            c = P["led"] if stripe else hexc("#2d2633")
            if yy == 220:
                c = hexc("#ffd36b") if stripe else hexc("#433a4c")
            cv.px(xx, yy, c)
        sc = 232 + (1 if (xx % 6) in (2, 3) else 0)
        cv.px(xx, sc, P["led"] if stripe else hexc("#2d2633"))
        cv.px(xx, sc + 1, P["ol"])
    cv.hl(10, 219, 70, P["ol"])
    cv.vl(9, 220, 13, P["ol"]); cv.vl(80, 220, 13, P["ol"])
    for xx in (14, 76):
        cv.vl(xx, 233, GY - 233, P["mt_1"])
    # counter
    cv.rect(16, 246, 58, 16, P["tn1"])
    cv.hl(16, 246, 58, P["tn4"])
    cv.hl(16, 247, 58, P["tn3"])
    outline_rect(cv, 16, 246, 58, 16)
    # crates
    for (cx, cy, s) in ((0, 248, 12), (2, 238, 9)):
        cv.rect(cx, cy, s, GY - cy if cy == 248 else 10, P["tn2"])
        outline_rect(cv, cx, cy, s, GY - cy if cy == 248 else 10)
        cv.hl(cx, cy + 3, s, P["tn1"])
    LIGHTS.append((45, 238, 40, (255, 190, 100), 0.18))


def workbudi(cv):
    x, w = 86, 82
    stucco(cv, x, 140, w, GY - 140, seed=3)
    # floor bands
    for yy in (180, 220):
        cv.rect(x - 2, yy, w + 4, 3, P["cr2"])
        cv.hl(x - 2, yy, w + 4, P["cr3"])
        outline_rect(cv, x - 2, yy, w + 4, 3)
    # parapet + rooftop
    cv.rect(x - 3, 134, w + 6, 6, P["cr1"]); cv.hl(x - 3, 134, w + 6, P["cr3"]); outline_rect(cv, x - 3, 134, w + 6, 6)
    # water tank on legs
    for lx in (94, 108):
        cv.vl(lx, 120, 14, P["mt_1"])
    cv.rect(91, 104, 21, 17, P["tn2"])
    for yy in range(105, 121, 3):
        cv.hl(91, yy, 21, P["tn1"])
    cv.vl(91, 104, 17, P["tn4"])
    outline_rect(cv, 91, 104, 21, 17)
    cv.rect(90, 101, 23, 3, P["rs2"]); outline_rect(cv, 90, 101, 23, 3)
    # mail funnel antenna
    cv.rect(146, 110, 3, 24, P["mt_2"]); outline_rect(cv, 146, 110, 3, 24)
    for k in range(9):
        cv.hl(141 + k // 2, 102 + k, 13 - k, P["mt_3"] if k < 2 else P["mt_2"])
    outline_rect(cv, 141, 102, 13, 9)
    cv.hl(141, 102, 13, P["mt_4"])
    # windows: two upper floors, three each
    for i, wx in enumerate((93, 118, 143)):
        win(cv, wx, 148, 15, 22, lit=True, seed=10 + i, silhouette=True)
        flowerbox(cv, wx - 1, 174, 17, 20 + i)
        win(cv, wx, 188, 15, 22, lit=i != 1, seed=30 + i, silhouette=i == 2)
    # sign
    led_sign(cv, 98, 207, "WORKBUDI", col="led", w=58, frame_col="rd")
    # ground floor: glass door + to-do board
    cv.rect(118, 228, 22, 34, P["ol"])
    ramp(cv, 119, 229, 20, 33, [P["li2"], P["li1"], P["li0"]])
    cv.vl(128, 229, 33, P["tn1"])
    cv.rect(116, 225, 26, 3, P["tn1"]); outline_rect(cv, 116, 225, 26, 3)
    LIGHTS.append((129, 248, 34, (255, 200, 120), 0.3))
    # board
    cv.rect(90, 230, 22, 18, P["tn1"]); outline_rect(cv, 90, 230, 22, 18)
    cv.rect(91, 231, 20, 16, hexc("#c9a978"))
    cv.text(92, 232, "TODO", P["tn0"])
    # mailbox
    cv.rect(152, 238, 10, 8, P["rs3"]); outline_rect(cv, 152, 238, 10, 8)
    cv.hl(152, 238, 10, P["rs4"])
    cv.rect(154, 241, 6, 1, P["ol"])
    cv.vl(156, 247, GY - 247, P["mt_1"])
    pipe(cv, 166, 140, GY - 2)
    ivy(cv, 88, 141, 60, 5)
    drape(cv, x - 3, x + 40, 134, 6, hang=10)


def zyron(cv):
    x, w = 182, 46
    # tower in purple-grey stone
    cv.rect(x, 150, w, GY - 150, P["pu1"])
    rnd = random.Random(4)
    for row, yy in enumerate(range(150, GY, 5)):
        off = (row % 2) * 5
        for xx in range(x - off, x + w, 10):
            c = rnd.choice((P["pu1"], P["pu2"], P["pu2"]))
            for j in range(4):
                for i in range(9):
                    if x <= xx + i < x + w:
                        cv.px(xx + i, yy + j, c)
            if x <= xx < x + w:
                cv.hl(max(x, xx), yy, 9, P["pu3"])
    cv.vl(x, 150, GY - 150, P["pu3"])
    cv.vl(x + w - 1, 150, GY - 150, P["pu0"])
    outline_rect(cv, x, 150, w, GY - 150)
    # balcony ring
    cv.rect(x - 4, 146, w + 8, 4, P["mt_2"]); cv.hl(x - 4, 146, w + 8, P["mt_3"]); outline_rect(cv, x - 4, 146, w + 8, 4)
    for xx in range(x - 4, x + w + 4, 4):
        cv.vl(xx, 140, 6, P["mt_1"])
    cv.hl(x - 4, 140, w + 8, P["mt_2"])
    # dome
    cx, cy, r = x + w // 2, 146, 22
    for yy in range(cy - r, cy):
        for xx in range(cx - r, cx + r + 1):
            d = math.hypot(xx - cx, (yy - cy) * 1.05)
            if d <= r:
                lv = (-(xx - cx) * 0.6 - (yy - cy) * 0.4) / r
                c = P["pu4"] if lv > 0.55 else P["pu3"] if lv > 0.2 else P["pu2"] if lv > -0.2 else P["pu1"]
                cv.px(xx, yy, c)
            elif d <= r + 1:
                cv.px(xx, yy, P["ol"])
    # telescope slit
    cv.rect(cx - 2, cy - r + 3, 5, r - 4, P["pu0"])
    cv.rect(cx - 1, cy - r + 4, 3, r - 6, hexc("#0f0c18"))
    # spire
    cv.vl(cx, cy - r - 18, 18, P["mt_3"])
    cv.vl(cx + 1, cy - r - 18, 18, P["mt_1"])
    cv.rect(cx - 2, cy - r - 2, 6, 2, P["mt_2"])
    # porthole windows with screens
    for i, yy in enumerate((160, 186)):
        win(cv, cx - 7, yy, 14, 14, lit=False, kind="round")
    LIGHTS.append((cx, 167, 22, (90, 220, 255), 0.25))
    LIGHTS.append((cx, 193, 22, (90, 220, 255), 0.25))
    # dish
    cv.rect(x + w, 176, 6, 2, P["mt_1"])
    for k in range(9):
        cv.vl(x + w + 6 + k // 3, 170 + k, 1, P["mt_4"])
    cv.rect(x + w + 6, 168, 2, 14, P["mt_3"])
    outline_rect(cv, x + w + 6, 168, 2, 14)
    # sign + door
    led_sign(cv, cx - 16, 208, "ZYRON", col="cy", w=32, frame_col="pu3")
    metal_door(cv, cx - 7, 230, 14, GY - 230)
    cv.rect(cx - 10, 226, 20, 3, P["mt_2"]); outline_rect(cv, cx - 10, 226, 20, 3)
    LIGHTS.append((cx, 228, 14, (255, 220, 150), 0.25))
    ivy(cv, x + 2, 150, 70, 12)
    ivy(cv, x + w - 3, 152, 40, 13)


def panther(cv):
    x, w = 244, 78
    # stone forge body
    cv.rect(x, 186, w, GY - 186, P["em3"])
    rnd = random.Random(6)
    for row, yy in enumerate(range(186, GY, 6)):
        off = rnd.randrange(8)
        for xx in range(x - off, x + w, rnd.choice((9, 11, 13))):
            bw = rnd.choice((8, 10, 12))
            c = rnd.choice((hexc("#5d5566"), hexc("#6d6475"), hexc("#7b7183")))
            for j in range(5):
                for i in range(bw - 1):
                    if x <= xx + i < x + w:
                        cv.px(xx + i, yy + j, c)
            if x <= xx < x + w:
                cv.hl(max(x, xx), yy, bw - 1, hexc("#8d8395"))
    outline_rect(cv, x, 186, w, GY - 186)
    # sloped rust roof
    for k in range(14):
        cv.hl(x - 4 + k // 2, 172 + k, w + 8 - k, P["rs3"] if k % 3 else P["rs2"])
    for xx in range(x - 4, x + w + 4, 5):
        cv.vl(xx, 172, 14, P["rs1"])
    cv.hl(x - 4, 172, w + 8, P["rs4"])
    outline_rect(cv, x - 4, 172, w + 8, 14)
    # chimneys
    for (cx, top) in ((x + 46, 128), (x + 60, 138)):
        cv.rect(cx, top, 10, 172 - top, P["rs2"])
        cv.vl(cx, top, 172 - top, P["rs3"])
        cv.vl(cx + 9, top, 172 - top, P["rs1"])
        for yy in range(top + 4, 172, 6):
            cv.hl(cx, yy, 10, P["rs1"])
        cv.rect(cx - 1, top - 3, 12, 3, P["rs3"])
        outline_rect(cv, cx - 1, top - 3, 12, 3)
        outline_rect(cv, cx, top, 10, 172 - top)
    # furnace arch
    fx, fy, fw = x + 8, 222, 26
    cv.rect(fx - 3, fy - 3, fw + 6, GY - fy + 3, hexc("#3d3640"))
    outline_rect(cv, fx - 3, fy - 3, fw + 6, GY - fy + 3)
    cv.rect(fx, fy, fw, GY - fy, hexc("#1a0f10"))
    r = fw // 2
    for yy in range(r):
        for xx in range(fw):
            if (xx + 0.5 - r) ** 2 + (yy - r) ** 2 > r * r:
                cv.px(fx + xx, fy + yy, hexc("#3d3640"))
    # anvil
    ax = x + 42
    cv.rect(ax, 250, 14, 3, P["mt_1"]); cv.rect(ax + 4, 253, 6, 5, P["mt_0"]); cv.rect(ax + 2, 258, 10, 4, P["mt_1"])
    cv.hl(ax, 250, 14, P["mt_3"])
    cv.rect(ax - 3, 250, 3, 2, P["mt_1"])
    outline_rect(cv, ax, 250, 14, 3)
    # gear emblem
    gx, gy, gr = x + 58, 206, 8
    for yy in range(gy - gr - 2, gy + gr + 3):
        for xx in range(gx - gr - 2, gx + gr + 3):
            d = math.hypot(xx - gx, yy - gy)
            ang = math.atan2(yy - gy, xx - gx)
            tooth = (math.cos(ang * 8) > 0.3)
            if d <= gr or (d <= gr + 2 and tooth):
                cv.px(xx, yy, P["rs4"] if d > 3 else P["rs1"])
                if d <= 2:
                    cv.px(xx, yy, hexc("#3d3640"))
    led_sign(cv, x + 6, 194, "PANTHER", col="led", w=36, frame_col="rs3")
    # small window
    win(cv, x + 50, 228, 16, 14, lit=True, seed=44)
    drape(cv, x - 4, x + 30, 172, 9, hang=8)


def edsteps(cv):
    x, w = 330, 70
    cv.rect(x, 190, w, GY - 190, P["bk2"])
    for row, yy in enumerate(range(190, GY, 3)):
        off = (row % 2) * 3
        for xx in range(x - off, x + w, 6):
            c = random.Random(xx * 7 + yy).choice((P["bk1"], P["bk2"], P["bk3"], P["bk2"]))
            for i in range(5):
                if x <= xx + i < x + w:
                    cv.px(xx + i, yy, c)
                    cv.px(xx + i, yy + 1, c)
            for i in range(6):
                if x <= xx + i < x + w:
                    cv.px(xx + i, yy + 2, P["mo"])
    cv.vl(x, 190, GY - 190, P["bk3"])
    outline_rect(cv, x, 190, w, GY - 190)
    # steep roof
    for k in range(40):
        half = int((w + 10) / 2 * (k / 40))
        cx = x + w // 2
        for xx in range(cx - half, cx + half + 1):
            c = P["gr2"] if (xx - cx) < 0 else P["gr1"]
            if (k % 4) == 3:
                c = P["gr0"]
            if xx == cx - half:
                c = P["gr3"]
            cv.px(xx, 150 + k, c)
        cv.px(cx - half - 1, 150 + k, P["ol"]); cv.px(cx + half + 1, 150 + k, P["ol"])
    cv.hl(x - 6, 190, w + 12, P["ol"])
    # clock tower
    tx = x + w // 2 - 9
    cv.rect(tx, 112, 18, 44, P["bk2"])
    for yy in range(112, 156, 3):
        cv.hl(tx, yy + 2, 18, P["mo"])
    outline_rect(cv, tx, 112, 18, 44)
    cv.rect(tx + 4, 120, 10, 12, hexc("#1a1014"))
    outline_rect(cv, tx + 4, 120, 10, 12)
    for k in range(14):
        cv.hl(tx - 2 + k * 11 // 14, 98 + k, 22 - k * 22 // 14, P["gr2"] if k % 3 else P["gr0"])
    cv.vl(tx + 9, 84, 14, P["mt_3"])
    # clock face
    cv.ellipse(tx + 9, 142, 5, 5, P["cr3"])
    cv.px(tx + 9, 140, P["ol"]); cv.px(tx + 9, 141, P["ol"]); cv.px(tx + 10, 142, P["ol"]); cv.px(tx + 11, 142, P["ol"])
    # arched windows + banners
    for i, wx in enumerate((336, 352, 382)):
        if wx == 352:
            continue
        win(cv, wx, 200, 10, 18, lit=True, kind="arch", seed=60 + i)
    for i, (bx, col) in enumerate(((337, "#ec8a3a"), (349, "#3fbf5a"), (373, "#38b8d8"), (385, "#7c5cc9"))):
        cv.rect(bx, 226, 7, 12, hexc(col))
        outline_rect(cv, bx, 226, 7, 12)
        cv.px(bx + 3, 229, P["cr3"]); cv.px(bx + 2, 230, P["cr3"]); cv.px(bx + 4, 230, P["cr3"]); cv.px(bx + 3, 231, P["cr3"])
        cv.px(bx, 238, hexc(col)); cv.px(bx + 6, 238, hexc(col))
        cv.hl(bx - 1, 225, 9, P["tn1"])
    # door
    dx = x + w // 2 - 7
    cv.rect(dx - 1, 236, 16, GY - 236, P["ol"])
    cv.rect(dx, 237, 14, GY - 237, P["tn1"])
    for xx in range(dx + 2, dx + 14, 3):
        cv.vl(xx, 238, GY - 238, P["tn0"])
    cv.px(dx + 11, 249, P["li2"])
    led_sign(cv, x + 14, 202, "EDSTEPS", col="led", w=0 or 36, frame_col="gr3") if False else None
    # plaque under the roof
    cv.rect(x + 16, 192, 38, 9, P["cr2"]); outline_rect(cv, x + 16, 192, 38, 9)
    cv.text(x + 21, 194, "EDSTEPS", P["gr0"])
    ivy(cv, x + w - 2, 192, 50, 21)
    LIGHTS.append((dx + 7, 250, 20, (255, 200, 130), 0.15))


def restoreproof(cv):
    # concrete vault
    x, w = 404, 34
    cv.rect(x, 214, w, GY - 214, P["mt_2"])
    for yy in range(214, GY, 8):
        cv.hl(x, yy, w, P["mt_1"])
    cv.vl(x, 214, GY - 214, P["mt_3"])
    outline_rect(cv, x, 214, w, GY - 214)
    cv.rect(x - 2, 210, w + 4, 4, P["mt_3"]); outline_rect(cv, x - 2, 210, w + 4, 4)
    # round vault door
    vx, vy, vr = x + 17, 242, 11
    for yy in range(vy - vr - 1, vy + vr + 2):
        for xx in range(vx - vr - 1, vx + vr + 2):
            d = math.hypot(xx - vx, yy - vy)
            if d <= vr:
                lv = (-(xx - vx) - (yy - vy)) / vr
                cv.px(xx, yy, P["mt_4"] if lv > 0.6 else P["mt_3"] if lv > 0 else P["mt_2"])
            elif d <= vr + 1:
                cv.px(xx, yy, P["ol"])
    for k in range(6):
        a = k / 6 * math.tau
        for rr in range(2, 8):
            cv.px(int(vx + math.cos(a) * rr), int(vy + math.sin(a) * rr), P["mt_1"])
    cv.ellipse(vx, vy, 2, 2, P["mt_1"])
    # glass dome (bell jar) greenhouse
    gx, gw = 442, 34
    cv.rect(gx, 250, gw, GY - 250, P["mt_1"])
    outline_rect(cv, gx, 250, gw, GY - 250)
    cx, cy, r = gx + gw // 2, 250, 16
    for yy in range(cy - r - 2, cy):
        for xx in range(cx - r - 1, cx + r + 2):
            d = math.hypot(xx - cx, (yy - cy) * 0.75)
            if d <= r:
                base = cv.get(xx, yy)
                tint = tuple(int(b * 0.6 + g * 0.4) for b, g in zip(base, P["gl2"]))
                cv.px(xx, yy, tint)
            elif d <= r + 1:
                cv.px(xx, yy, P["gl3"])
    for k in range(6):
        cv.px(cx - 9 + k // 2, cy - 14 + k, P["gl4"])
    cv.vl(cx, cy - 22, 2, P["mt_3"])
    cv.rect(cx - 1, cy - 23, 3, 1, P["mt_4"])
    # sign
    cv.rect(x - 2, 198, 76, 10, hexc("#1b141d")); outline_rect(cv, x - 2, 198, 76, 10)
    cv.hl(x - 2, 198, 76, P["gl3"])
    cv.text(x + 12, 201, "RESTOREPROOF", P["gl4"])
    LIGHTS.append((x + 36, 203, 40, (150, 230, 220), 0.18))


def pot(cv, x, seed, flower=None):
    rnd = random.Random(seed)
    cv.rect(x - 3, GY - 6, 7, 6, P["rs3"])
    cv.hl(x - 4, GY - 7, 9, P["rs4"])
    cv.vl(x + 3, GY - 6, 6, P["rs2"])
    outline_rect(cv, x - 4, GY - 7, 9, 7)
    for _ in range(14):
        dx, dy = rnd.randint(-4, 4), rnd.randint(-13, -8)
        if dx * dx / 16 + (dy + 10) ** 2 / 9 <= 1.2:
            cv.px(x + dx, GY + dy, rnd.choice((P["f3"], P["f4"], P["f5"])))
    if flower:
        for _ in range(4):
            cv.px(x + rnd.randint(-3, 3), GY + rnd.randint(-13, -9), hexc(flower))


def barrel(cv, x):
    cv.rect(x - 4, GY - 12, 9, 12, P["tn2"])
    for yy in (GY - 10, GY - 4):
        cv.hl(x - 4, yy, 9, P["mt_1"])
    cv.vl(x - 3, GY - 12, 12, P["tn4"])
    cv.vl(x + 3, GY - 12, 12, P["tn1"])
    outline_rect(cv, x - 4, GY - 12, 9, 12)
    cv.hl(x - 3, GY - 13, 7, P["tn3"])


def string_lights(cv, x0, y0, x1, y1, sag, seed):
    cols = [(255, 214, 120), (255, 150, 170), (120, 230, 255), (255, 190, 90)]
    n = int(abs(x1 - x0))
    k = 0
    for i in range(n + 1):
        f = i / n
        x = x0 + (x1 - x0) * f
        y = y0 + (y1 - y0) * f + sag * 4 * f * (1 - f)
        cv.px(int(x), int(y), P["ol"])
        if i % 5 == 2:
            c = cols[(k + seed) % 4]
            cv.px(int(x), int(y) + 1, c)
            cv.px(int(x), int(y) + 2, tuple(min(255, v + 40) for v in c))
            LIGHTS.append((int(x), int(y) + 2, 7, c, 0.35))
            k += 1


def props(cv):
    string_lights(cv, 74, 198, 86, 184, 6, 0)
    string_lights(cv, 168, 186, 182, 168, 6, 1)
    string_lights(cv, 228, 168, 244, 188, 6, 2)
    string_lights(cv, 322, 192, 330, 192, 4, 3)
    string_lights(cv, 400, 196, 404, 212, 3, 1)
    for (x, sd, fl) in ((112, 1, "#f2d04c"), (146, 2, "#e0464f"), (176, 3, None), (231, 4, "#f28fb3"),
                        (360, 5, "#f2d04c"), (322, 6, None), (438, 7, "#ff9a6a")):
        pot(cv, x, sd, fl)
    barrel(cv, 170)
    barrel(cv, 302)
    barrel(cv, 312)
    # sacks and a little bench
    cv.rect(286, GY - 6, 8, 6, P["cr1"]); cv.hl(286, GY - 6, 8, P["cr2"]); outline_rect(cv, 286, GY - 6, 8, 6)
    cv.rect(392, GY - 6, 12, 2, P["tn2"]); cv.hl(392, GY - 6, 12, P["tn4"]); outline_rect(cv, 392, GY - 6, 12, 2)
    cv.vl(393, GY - 4, 4, P["tn1"]); cv.vl(402, GY - 4, 4, P["tn1"])


def build():
    LIGHTS.clear()
    cv = Canvas(W, H)
    sky(cv)
    # mid-ground giant trees (behind the buildings)
    big_tree(cv, 176, GY, 70, 110, 3)
    big_tree(cv, 330, GY, 92, 96, 7)
    # low bushes behind the street
    for (x, y, rx) in ((60, 250, 30), (232, 248, 20), (402, 248, 26), (474, 250, 16)):
        clumps(cv, x, y, rx, 10, 10, [P["f0"], P["f1"], P["f2"], P["f3"], P["f4"]], seed=x)
    ground(cv)
    spread_stall(cv)
    workbudi(cv)
    zyron(cv)
    panther(cv)
    edsteps(cv)
    restoreproof(cv)
    props(cv)
    # street lamps
    for lx in (80, 172, 238, 324, 398):
        cv.rect(lx, GY - 30, 2, 30, P["mt_0"])
        cv.rect(lx - 1, GY - 2, 4, 2, P["mt_1"])
        cv.rect(lx - 3, GY - 38, 8, 8, P["li2"])
        cv.rect(lx - 2, GY - 37, 6, 6, P["li3"])
        outline_rect(cv, lx - 3, GY - 38, 8, 8)
        cv.rect(lx - 2, GY - 40, 6, 2, P["mt_0"])
        LIGHTS.append((lx + 1, GY - 34, 46, (255, 200, 120), 0.32))
    # foreground grass tufts along the street edge
    rnd = random.Random(5)
    for x in range(0, W, 2):
        if rnd.random() < 0.35:
            h = rnd.randint(2, 5)
            for j in range(h):
                cv.px(x, GY + 9 - j, P["f2"] if j < h - 1 else P["f4"])
    return cv


def apply_lights(arr, lights, t):
    out = arr.astype(np.float32)
    # dusk grade: cool the shadows a little
    out *= np.array(TH["amb"], np.float32)
    for (x, y, r, col, s) in lights:
        s = s * TH["lscale"]
        x0, x1 = int(max(0, x - r)), int(min(W, x + r + 1))
        y0, y1 = int(max(0, y - r)), int(min(H, y + r + 1))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / r
        f = np.clip(1 - d, 0, 1) ** 2 * s
        out[y0:y1, x0:x1] += f[..., None] * np.array(col, np.float32)
    return np.clip(out, 0, 255).astype(np.uint8)


def reflect(arr, t):
    """Canal under the embankment: a clear, glassy mirror of the town with glints."""
    out = arr.copy()
    water = np.array(hexc(TH["water"][0]), np.float32)
    glint = hexc(TH["water"][1])
    for y in range(WL, H):
        src = GY - 6 - (y - WL) * 2.4
        sy = int(max(0, min(H - 1, src)))
        amp = 0.6 + (y - WL) / 18
        shift = int(round(math.sin(y * 0.8 + t / NF * math.tau * 8) * amp))
        row = np.roll(arr[sy].astype(np.float32), shift, axis=0)
        depth = (y - WL) / (H - WL)
        mix = TH["mix"] + depth * 0.18
        out[y] = np.clip(row * (1 - mix) + water * mix, 0, 255).astype(np.uint8)
        if (y - WL) % 3 == 0:
            band = (np.arange(W) + t * (2 + (y % 2)) + y * 11) % 41 < 2
            out[y, band] = glint
    # crystal glints that bloom and fade
    rnd = random.Random(3)
    for k in range(28):
        gx, gy = rnd.randrange(4, W - 4), rnd.randrange(WL + 3, H - 3)
        ph = (t + rnd.randrange(NF)) % 32
        if ph < 3:
            out[gy, gx] = (255, 255, 255)
        elif ph < 6:
            out[gy, gx] = (255, 255, 255)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                out[gy + dy, gx + dx] = glint
        elif ph < 8:
            out[gy, gx] = glint
    out[WL] = P["em1"]
    out[WL + 1] = np.clip(out[WL + 1].astype(np.int32) + 30, 0, 255).astype(np.uint8)
    return out


def frame(base, t):
    cv = base.copy()
    lights = list(LIGHTS)
    sprites = []

    # stars twinkle in the upper sky
    rnd = random.Random(1)
    for k in range(40):
        x, y = rnd.randrange(W), rnd.randrange(4, 70)
        if k < 40 * TH["stars"] and cv.get(x, y) in (P["s0"], P["s1"], P["s2"]) and ((t // 4 + k * 5) % 24) < 18:
            cv.px(x, y, P["cl3"] if (t // 4 + k) % 6 else P["s6"])

    # chimney smoke (forge) and steam (workbudi tank)
    for (sx, sy, seed) in ((295, 124, 0), (309, 134, 9), (101, 98, 5)):
        for k in range(5):
            ph = (t + k * 10 + seed) % 48
            yy = sy - ph // 2
            xx = sx + int(math.sin((ph + seed) / 6) * 2) + ph // 8
            sz = 4 if ph < 14 else (3 if ph < 30 else 2)
            col = P["cl2"] if ph < 24 else P["cl1"]
            cv.rect(xx - sz // 2, yy - sz // 2, sz, sz, col)

    # LED ticker on the stall counter
    msg = TH["ticker"] or "BID 101.24  ASK 101.26  SPREAD +0.02  "
    strip = Canvas(192, 5, hexc("#1b141d"))
    xx = 0
    while xx < 192:
        xx += strip.text(xx, 0, msg, P["led"]) + 1
    off = (t * 1) % 192
    cv.rect(19, 249, 52, 9, hexc("#1b141d"))
    outline_rect(cv, 19, 249, 52, 9)
    for j in range(5):
        for i in range(50):
            c = tuple(int(v) for v in strip.a[j, (i + off) % 192])
            cv.px(20 + i, 251 + j, c if c != hexc("#1b141d") else P["ledd"] if (i + j) % 2 == 0 else c)
    lights.append((45, 253, 22, (255, 170, 60), 0.2))
    # stall keeper + coins
    kp = person("right", 0, shirt=("black2", "black", "gold"), cap="visor")
    keep = Spr()
    for (dx, dy), c in kp.p.items():
        if dy <= -6:
            keep.p[(dx, dy)] = c
    keep.blit(cv, 34, 252 + (t // 8) % 2)
    cv.rect(16, 246, 58, 2, P["tn4"])
    for i, cx in enumerate((50, 56, 62)):
        h = 1 + (t // 12 + i) % 3
        for j in range(h):
            cv.rect(cx, 244 - j * 2, 4, 2, P["led"])
            cv.hl(cx, 244 - j * 2, 4, hexc("#ffe08a"))

    # WorkBudi: messages fly into the rooftop funnel, cards appear on the board
    kinds = ["mail", "chat", "cal", "note"]
    for k in range(4):
        u = (t - k * 48) % NF
        if u < 36:
            f = u / 36
            sx_ = [20, 240, 60, 300][k]
            x = sx_ + (147 - sx_) * f
            y = 40 + (100 - 40) * f - math.sin(f * math.pi) * 30
            e = envelope(kinds[k])
            sprites.append((0, lambda cv, e=e, x=x, y=y: e.blit(cv, int(x), int(y))))
    if any(((t - k * 48) % NF) in range(36, 44) for k in range(4)):
        lights.append((147, 104, 14, (255, 230, 150), 0.5))
    n_cards = 2 + (t // 48)
    cols = [hexc("#f6d24c"), hexc("#74f0ff"), hexc("#f290b3"), hexc("#9ef07b"), hexc("#faf8f2"), hexc("#ec8a3a")]
    for i in range(min(6, n_cards)):
        cx, cy = 92 + (i % 3) * 6, 238 + (i // 3) * 4
        cv.rect(cx, cy, 5, 3, cols[i])
        cv.px(cx + 2, cy, P["rd"])
    # windows flicker: someone moves in the upper office
    if (t // 24) % 2:
        cv.rect(121, 160, 3, 9, P["li0"])
    # Budi wheels a cart of finished work east along the street
    u = t % NF
    cx = int(-20 + u / NF * (W + 40))
    def draw_cart(cv, cx=cx, u=u):
        cart = Spr()
        cart.rect(-8, -9, 14, 6, P["tn2"]); cart.hl(-8, -9, 14, P["tn4"])
        cart.rect(-7, -14, 5, 5, P["cr2"]); cart.rect(-1, -13, 4, 4, hexc("#4a68a6")); cart.rect(-4, -17, 4, 3, hexc("#ec8a3a"))
        wh = P["mt_0"] if (u // 2) % 2 else P["mt_1"]
        cart.rect(-7, -3, 3, 3, wh); cart.rect(2, -3, 3, 3, wh)
        cart.outline()
        cart.blit(cv, cx, GY + 6)
        budi(u).blit(cv, cx - 14, GY + 6)
    sprites.append((GY + 6, draw_cart))

    # Zyron: screens scroll, spire blinks, robot talks
    cx = 205
    for i, yy in enumerate((162, 188)):
        for j in range(4):
            ln = 2 + ((t // 3 + j * 3 + i * 5) % 7)
            cv.hl(cx - 4, yy + 3 + j * 2, ln, P["cy"] if j % 2 == 0 else hexc("#9ef07b"))
    if (t // 8) % 2 == 0:
        cv.rect(cx, 103, 2, 2, P["rd"])
        lights.append((cx + 1, 104, 10, (255, 80, 90), 0.6))
    rb = zyron_bot(t)
    rx = 222
    sprites.append((GY, lambda cv, rb=rb: rb.blit(cv, rx, GY)))
    u = t % 32
    for k in range(3):
        rr = u // 3 + k * 3
        if rr < 10:
            for dy in range(-rr // 2 - 1, rr // 2 + 2):
                cv.px(rx + 7 + rr, GY - 10 + dy, P["pu4"] if k == 0 else P["cy"])

    # Panther: furnace fire, the agent loop orbiting the gear, birds on the roof, cat on the ledge
    fx, fy = 244 + 8, 222
    ph = t / 24 * math.tau
    # logs
    cv.rect(fx + 5, GY - 4, 16, 3, P["tn1"]); cv.hl(fx + 5, GY - 4, 16, P["tn2"])
    cv.rect(fx + 8, GY - 6, 10, 2, P["tn0"])
    for i in range(22):
        xx = fx + 2 + i
        env = math.sin(i / 21 * math.pi)
        h = env * (11 + 4 * math.sin(i * 0.9 + ph) + 3 * math.sin(i * 0.43 - ph * 2)) + 2
        for j in range(int(h)):
            f = j / max(1, h)
            c = P["li3"] if f < 0.25 else P["li2"] if f < 0.55 else P["li1"] if f < 0.8 else P["li0"]
            if f > 0.8 and (xx + j) % 2:
                continue
            cv.px(xx, GY - 3 - j, c)
    for k in range(6):
        u2 = (t * 2 + k * 13) % 48
        ex = fx + 6 + (k * 5) % 16 + int(math.sin((u2 + k) / 5) * 2)
        ey = GY - 14 - u2 // 2
        if ey > 224:
            cv.px(ex, ey, P["li1"] if u2 < 24 else P["li0"])
    lights.append((fx + 13, GY - 8, 46, (255, 140, 60), 0.45 + 0.08 * math.sin(t / 3)))
    gx, gy = 244 + 58, 206
    for k, col in enumerate((P["cy"], P["li2"], P["pu4"])):
        a = t / 48 * math.tau + k * math.tau / 3
        ox, oy = gx + math.cos(a) * 13, gy + math.sin(a) * 6
        cv.rect(int(ox), int(oy), 2, 2, col)
        lights.append((ox, oy, 6, (200, 220, 255), 0.4))
    bcols = ["tgblue", "dcblue", "slack", "white", "mtx", "termg"]
    for k in range(6):
        u = (t - k * 32) % NF
        perch = (252 + k * 7, 170)
        if u < 30:
            f = u / 30
            x = -10 + (perch[0] + 10) * f if k % 2 else W + 10 - (W + 10 - perch[0]) * f
            y = 60 + (perch[1] - 60) * f - math.sin(f * math.pi) * 20
            b = bird(t, bcols[k])
        elif u < 76:
            x, y = perch
            b = Spr(); c = C[bcols[k]]
            b.rect(-1, -2, 3, 2, c); b.px(2, -2, C["orange"]); b.px(-2, -1, c); b.outline()
        elif u < 96:
            f = (u - 76) / 20
            x, y = perch[0] + f * 40, perch[1] - f * 80
            b = bird(t, bcols[k])
        else:
            continue
        sprites.append((1, lambda cv, b=b, x=int(x), y=int(y): b.blit(cv, x, y)))
    ct = cat((t // 12) % 2 if (t // 48) % 2 else 0, "left")
    sprites.append((2, lambda cv, ct=ct: ct.blit(cv, 236, 186)))

    # EdSteps: bell swings, a student walks over from the academy
    sw = [0, 1, 0, -1][(t // 8) % 4]
    tx = 330 + 35 - 9
    cv.rect(tx + 6 + sw, 123, 6, 6, P["led"])
    cv.hl(tx + 6 + sw, 123, 6, hexc("#ffe08a"))
    cv.rect(tx + 5 + sw, 128, 8, 2, hexc("#b17d1b"))
    lights.append((tx + 9, 126, 10, (255, 200, 90), 0.3))
    u = t % NF
    if u < 90:
        sx, face = 372 - u * 0.9, "left"
    elif u < 102:
        sx, face = 372 - 81, "down"
    else:
        sx, face = 291 + (u - 102) * 0.9, "right"
    st = person(face, (t // 3) % 4 if face != "down" else 0, shirt=("red2", "red2", "white"), hair="hair2",
                pants=("navy2", "black"), cap="grad")
    sprites.append((GY - 1, lambda cv, st=st, x=int(sx): st.blit(cv, x, GY - 1)))

    # RestoreProof: a backup arrives, the plant regrows under glass, lamps give the verdict
    u = t % NF
    gx, gy = 442 + 17, 250
    grow = 0 if u < 40 else min(10, (u - 40) // 6)
    if u >= 150:
        grow = 10
    for j in range(grow):
        cv.px(gx, gy - 1 - j, P["f3"])
        if j % 3 == 1:
            cv.px(gx - 1 - (j % 2), gy - 1 - j, P["f5"])
            cv.px(gx + 1 + (j % 2), gy - 2 - j, P["f4"])
    if grow >= 10:
        cv.rect(gx - 1, gy - 13, 3, 3, hexc("#ff8f8f"))
        cv.px(gx, gy - 12, P["li3"])
    lamps = [hexc("#3fbf5a"), hexc("#f6d24c"), hexc("#cf443d"), hexc("#7c5cc9"), hexc("#b8bccb")]
    for k in range(5):
        on = (40 <= u < 110 and ((u - 40) // 5) % 5 == k) or (u >= 110 and k == 0)
        c = lamps[k] if on else hexc("#2a2530")
        cv.rect(407 + k * 6, 218, 4, 4, c)
        outline_rect(cv, 407 + k * 6, 218, 4, 4)
        if on:
            lights.append((409 + k * 6, 220, 10, lamps[k], 0.5))
    if u >= 116 and (u // 8) % 2 == 0:
        cv.text(410, 226, "PASS", hexc("#9ef07b"))
    # the backup crate rolls in on a little rail trolley
    if u < 40:
        bx = int(380 + u * 1.5)
        def draw_crate(cv, bx=bx):
            cv.rect(bx - 5, GY - 9, 10, 7, P["tn3"]); outline_rect(cv, bx - 5, GY - 9, 10, 7)
            cv.hl(bx - 5, GY - 9, 10, P["tn5"])
            cv.rect(bx - 2, GY - 7, 4, 3, hexc("#22325a"))
            cv.px(bx - 1, GY - 6, P["cy"])
            cv.rect(bx - 4, GY - 2, 2, 2, P["mt_0"]); cv.rect(bx + 2, GY - 2, 2, 2, P["mt_0"])
        sprites.append((GY, draw_crate))

    # Suraj walks the street and checks on each place
    stops = [(52, "coin"), (128, "mail"), (210, "bolt"), (284, "fire"), (366, "cap"), (424, "check")]
    seg = NF // len(stops)
    k = t // seg
    u = t % seg
    x0 = stops[k][0]
    x1 = stops[(k + 1) % len(stops)][0]
    if u < 14:
        sx, face, step = x0, "up", 0
        sprites.append((999, lambda cv, ic=stops[k][1], x=x0: bubble_icon(cv, x, GY - 20, ic)))
    else:
        f = (u - 14) / (seg - 14)
        if k == len(stops) - 1:
            # walk back to the start along the street
            sx = x0 + (stops[0][0] - x0) * f
            face = "left"
        else:
            sx = x0 + (x1 - x0) * f
            face = "right"
        step = (t // 3) % 4
    me = person(face, step)
    if TH["umbrella"]:
        for dx in range(-7, 8):
            hh = int(math.sqrt(max(0, 49 - dx * dx)) * 0.55)
            for j in range(hh + 1):
                me.px(dx, -22 - j, hexc("#c8302e") if (dx + 7) // 3 % 2 == 0 else hexc("#f3e7c9"))
        me.px(0, -29, P["mt_1"])
        for j in range(-22, -14):
            me.px(1, j, P["mt_1"])
        me.outline(P["ol"])
    sprites.append((GY + 1, lambda cv, me=me, x=int(sx): me.blit(cv, x, GY + 1)))

    if HOOKS["sprites"]:
        HOOKS["sprites"](cv, t, lights, sprites)
    for _, fn in sorted(sprites, key=lambda s: s[0]):
        fn(cv)

    # fireflies around the trees
    rnd = random.Random(7)
    for k in range(16 if TH["fireflies"] else 0):
        bx, by = rnd.randrange(W), rnd.randrange(90, 240)
        a = t / NF * math.tau * (1 + k % 3) + k
        x, y = int(bx + math.cos(a) * 6), int(by + math.sin(a * 2) * 4)
        if ((t + k * 9) % 32) < 20:
            cv.px(x, y, P["li3"])
            lights.append((x, y, 5, (255, 240, 150), 0.5))

    arr = apply_lights(cv.a, lights, t)
    arr = reflect(arr, t)
    if HOOKS["pixels"]:
        arr = HOOKS["pixels"](arr, t)
    return arr


def bubble_icon(cv, x, y, icon):
    from sprites import bubble
    bubble(cv, x, y, icon)


def foreground_mask():
    """Giant dark tree silhouettes at the top corners."""
    m = np.zeros((H, W), bool)
    rnd = random.Random(12)
    yy, xx = np.mgrid[0:H, 0:W]
    for (cx, cy, rx, ry, n) in ((10, 10, 70, 46, 40), (470, 4, 64, 40, 36)):
        for _ in range(n):
            a = rnd.random() * math.tau
            d = math.sqrt(rnd.random())
            x = cx + math.cos(a) * rx * d
            y = cy + math.sin(a) * ry * d
            r = rnd.uniform(6, 12)
            m |= (xx - x) ** 2 + (yy - y) ** 2 <= r * r
    # ragged leaf edge
    noise = np.random.default_rng(3).random((H, W))
    edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    m[edge & (noise < 0.5)] = False
    grow = (~m) & (np.roll(m, 1, 0) | np.roll(m, 1, 1)) & (noise > 0.8)
    m |= grow
    # hanging vines
    for vx in list(range(6, 80, 9)) + list(range(410, 478, 8)):
        top = np.nonzero(m[:, vx])[0]
        if len(top) == 0:
            continue
        y = top.max()
        ln = rnd.randint(6, 30)
        x = vx
        for j in range(ln):
            m[min(H - 1, y + j), x] = True
            if rnd.random() < 0.3:
                x += rnd.choice((-1, 1))
                x = max(0, min(W - 1, x))
            if j % 3 == 0:
                m[min(H - 1, y + j), max(0, x - 1)] = True
    return m


def quantize_all(frames, n=255, extra=()):
    idx = sorted(set(list(range(0, len(frames), max(1, len(frames) // 8))) + [i for i in extra if i < len(frames)]))
    sample = np.concatenate([frames[i] for i in idx], axis=0)
    pal_img = Image.fromarray(sample).quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out = []
    for f in frames:
        q = Image.fromarray(f).quantize(palette=pal_img, dither=Image.Dither.NONE)
        out.append(np.array(q.convert("RGB")))
    return out


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "street.gif"
    base = build()
    fg = foreground_mask()
    frames = []
    for t in range(NF):
        a = frame(base, t)
        frames.append(a)
    frames = quantize_all(frames)
    if "--png" in sys.argv:
        pre = sys.argv[sys.argv.index("--png") + 1]
        for ti in (0, 70, 140):
            Image.fromarray(np.repeat(np.repeat(frames[ti], 2, 0), 2, 1)).save(f"{pre}_{ti}.png")
    if "--nogif" not in sys.argv:
        print(save_gif(frames, out, delay_ms=90, scale=2))


if __name__ == "__main__":
    main()
