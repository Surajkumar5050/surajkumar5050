"""Name plate v2: a blossom-street storefront whose sign carries Suraj's name,
with jungle cliffs and waterfalls behind it. Front view, daylight, looping.

    python nameplate2.py out.gif [--png prefix]
"""
import math
import random
import sys

import numpy as np
from PIL import Image

from pixlib import Canvas, hexc, save_gif, text_width
from sprites import C as SC, Spr, budi, person
from street import clumps, ramp, quantize_all

W, H = 480, 184
NF = 96
NAME = "SURAJ KUMAR SAHOO"
SUB = "FOUNDING AI ENGINEER AT WORKBUDI"

Q = {k: hexc(v) for k, v in {
    "ol": "#21161f",
    "sk0": "#2f86d1", "sk1": "#3f98da", "sk2": "#55abe2", "sk3": "#73c0ea", "sk4": "#98d4f0", "sk5": "#bfe5f5",
    "cw0": "#8ccbe9", "cw1": "#b8e0f3", "cw2": "#e3f5fc", "cw3": "#ffffff",
    "fc0": "#7f9bb4", "fc1": "#93afc5", "fc2": "#a9c3d4", "fj0": "#6c9f9c", "fj1": "#86bcae", "fj2": "#a5d3bd",
    "r0": "#36354a", "r1": "#4c4a62", "r2": "#64627b", "r3": "#7e7b93", "r4": "#9b97ab", "r5": "#bcb7c6",
    "j0": "#1d4636", "j1": "#2a6544", "j2": "#3c854b", "j3": "#5aa853", "j4": "#88cf67", "j5": "#c0eb88",
    "wf0": "#5aa3c9", "wf1": "#8fcbe4", "wf2": "#c9eaf6", "wf3": "#ffffff",
    "c0": "#7a2f52", "c1": "#b04f7c", "c2": "#dd7ca3", "c3": "#f4a6c4", "c4": "#ffd0e2", "c5": "#fff0f6",
    "t0": "#3e2524", "t1": "#5e3a33", "t2": "#7f5043", "t3": "#9e6a55",
    "s0": "#4b4e5b", "s1": "#686b78", "s2": "#888b97", "s3": "#a9abb5", "s4": "#cbcdd4",
    "rr0": "#6a1a22", "rr1": "#962a2d", "rr2": "#c23c35", "rr3": "#de5c48", "rr4": "#f08a6a",
    "pl0": "#b6a080", "pl1": "#d6c3a1", "pl2": "#ecdcbd", "pl3": "#faf1dc",
    "wd0": "#3f2a20", "wd1": "#5e3d2b", "wd2": "#7d5438", "wd3": "#9f6f48", "wd4": "#c4925e",
    "gl0": "#4f9bc9", "gl1": "#7cc0e4", "gl2": "#b4e2f5", "gl3": "#ecfaff",
    "sd0": "#9d8c80", "sd1": "#bba99a", "sd2": "#d6c6b6", "sd3": "#e9ddd0", "curb": "#857a76", "road": "#5b5a66",
    "mb0": "#8e1f25", "mb1": "#c8302e", "mb2": "#e2483e", "mb3": "#f27a66",
    "gold": "#f1b62c", "gold2": "#b17d1b", "li": "#ffe39a", "li2": "#ffbf55",
    "mg0": "#2c5a3a", "mg1": "#3f7d46", "mg2": "#5ea255", "mg3": "#86c766",
}.items()}


def ol_rect(cv, x, y, w, h, c=None):
    c = c or Q["ol"]
    cv.hl(x - 1, y - 1, w + 2, c)
    cv.hl(x - 1, y + h, w + 2, c)
    cv.vl(x - 1, y, h, c)
    cv.vl(x + w, y, h, c)


# ------------------------------------------------------------------ background

def sky(cv):
    ramp(cv, 0, 0, W, 120, [Q["sk0"], Q["sk1"], Q["sk2"], Q["sk3"], Q["sk4"], Q["sk5"]])
    rnd = random.Random(4)
    # wispy streaks like high cirrus
    for (x, y, ln) in ((20, 14, 70), (60, 20, 40), (300, 10, 90), (360, 18, 50), (200, 30, 60), (420, 34, 40)):
        cv.hl(x, y, ln, Q["cw2"])
        cv.hl(x + 6, y + 1, ln - 14, Q["cw1"])
        cv.hl(x - 6, y - 1, ln // 2, Q["cw1"])
    # puffy clouds with flat shaded bottoms
    for (cx, cy, rx, n) in ((250, 44, 46, 18), (100, 56, 36, 14), (400, 60, 40, 16)):
        clumps(cv, cx, cy, rx, 8, n, [Q["cw0"], Q["cw0"], Q["cw1"], Q["cw2"], Q["cw3"], Q["cw3"]],
               seed=cx, outline=False, leafy=False, rmin=5, rmax=11)
        for xx in range(cx - rx - 10, cx + rx + 10):
            for yy in range(cy + 5, cy + 14):
                if cv.get(xx, yy) in (Q["cw1"], Q["cw2"], Q["cw3"]):
                    cv.px(xx, yy, Q["cw0"] if yy > cy + 8 else Q["cw1"])


def far_cliffs(cv):
    rnd = random.Random(5)
    x = 0
    while x < W:
        w = rnd.randint(30, 60)
        top = rnd.randint(64, 84)
        cv.rect(x, top, w, 130 - top, Q["fc0"])
        cv.hl(x, top, w, Q["fc2"])
        cv.vl(x, top, 130 - top, Q["fc1"])
        for yy in range(top + 6, 130, rnd.randint(7, 11)):
            cv.hl(x + 2, yy, w - 4, Q["fc1"])
        clumps(cv, x + w // 2, top - 2, w * 0.55, 5, 8, [Q["fj0"], Q["fj0"], Q["fj0"], Q["fj1"], Q["fj2"]],
               seed=x, outline=False, rmin=4, rmax=7)
        x += w - 4


def boulder(cv, x, y, w, h, seed):
    rnd = random.Random(seed)
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            # rounded corners
            cx = min(xx - x, x + w - 1 - xx)
            cy = min(yy - y, y + h - 1 - yy)
            if cx + cy < 3:
                continue
            fy = (yy - y) / h
            fx = (xx - x) / w
            if yy - y < 3:
                c = Q["r5"] if yy - y == 0 else Q["r4"]
            elif fx < 0.12:
                c = Q["r3"]
            elif fx > 0.86 or fy > 0.82:
                c = Q["r1"]
            else:
                c = Q["r2"] if (rnd.random() > 0.08) else Q["r3"]
            cv.px(xx, yy, c)
    # outline
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            cx = min(xx - x, x + w - 1 - xx)
            cy = min(yy - y, y + h - 1 - yy)
            if cx + cy == 3 or (cx == 0 and cy >= 3) or (cy == 0 and cx >= 3):
                cv.px(xx, yy, Q["r0"])
    # cracks + moss
    for _ in range(max(1, w // 14)):
        cx, cy = rnd.randrange(x + 4, x + w - 4), rnd.randrange(y + 5, y + h - 3)
        for k in range(rnd.randint(4, 9)):
            cv.px(cx, cy, Q["r1"])
            cv.px(cx + 1, cy, Q["r3"])
            cy += 1
            cx += rnd.choice((-1, 0, 1))
    for xx in range(x + 2, x + w - 2):
        if rnd.random() < 0.35:
            cv.px(xx, y, Q["j3"])
            if rnd.random() < 0.4:
                cv.px(xx, y + 1, Q["j2"])


def hanging_vine(cv, x, y, ln, seed):
    rnd = random.Random(seed)
    for j in range(ln):
        cv.px(x, y + j, Q["j1"])
        if j % 2 == 0:
            cv.px(x + rnd.choice((-1, 1)), y + j, Q["j3"])
        if rnd.random() < 0.2:
            x += rnd.choice((-1, 1))
    cv.px(x, y + ln, Q["j4"])


def near_cliffs(cv):
    # stacked boulders, then jungle on top
    blocks = [(0, 60, 44, 40), (40, 74, 40, 30), (10, 96, 60, 34), (70, 88, 50, 40), (112, 64, 46, 34),
              (150, 54, 58, 40), (200, 70, 40, 28), (236, 58, 54, 44), (284, 72, 44, 34), (322, 60, 50, 40),
              (366, 76, 44, 30), (404, 62, 46, 44), (444, 82, 40, 34), (130, 96, 60, 34), (250, 98, 70, 30),
              (350, 100, 60, 30), (420, 104, 60, 30)]
    for i, (x, y, w, h) in enumerate(blocks):
        boulder(cv, x, y, w, h, seed=i * 7)
    pal = [Q["j0"], Q["j1"], Q["j2"], Q["j3"], Q["j4"], Q["j5"]]
    for (cx, cy, rx, n) in ((30, 56, 40, 26), (130, 60, 34, 20), (190, 50, 40, 26), (262, 54, 40, 26),
                            (350, 56, 40, 24), (430, 58, 40, 26)):
        clumps(cv, cx, cy, rx, 9, n, pal, seed=cx * 3, rmin=4, rmax=9)
    rnd = random.Random(8)
    for x in range(4, W, 7):
        if rnd.random() < 0.6:
            hanging_vine(cv, x, rnd.randint(60, 68), rnd.randint(6, 26), x)


def waterfall(cv, x, top, bottom, w, t, seed):
    rnd = random.Random(seed)
    ph = [rnd.randrange(16) for _ in range(w)]
    for i in range(w):
        xx = x + i
        edge = i == 0 or i == w - 1
        for yy in range(top, bottom):
            v = (yy - t * 3 + ph[i]) % 16
            if edge:
                c = Q["wf0"] if v > 3 else Q["wf1"]
            elif v < 2:
                c = Q["wf3"]
            elif v < 5:
                c = Q["wf2"]
            elif v < 11:
                c = Q["wf1"]
            else:
                c = Q["wf2"] if (i % 3 == 1) else Q["wf1"]
            cv.px(xx, yy, c)
    # the lip where water tips over
    cv.hl(x - 1, top, w + 2, Q["wf3"])
    cv.hl(x - 1, top + 1, w + 2, Q["wf2"])
    # mist puffs at the base
    for k in range(5):
        u = (t * 2 + k * 19) % 48
        mx = x - 3 + (k * 7) % (w + 6)
        my = bottom - u // 8
        sz = 3 if u < 24 else 2
        cv.rect(mx, my, sz, sz, Q["wf3"] if u < 30 else Q["wf2"])


# ------------------------------------------------------------------ foreground pieces

def cherry_tree(cv, x, base, top, spread, seed, flip=False):
    rnd = random.Random(seed)
    # trunk + branches
    for yy in range(top + 30, base):
        f = (yy - top - 30) / max(1, base - top - 30)
        hw = int(4 + f * 4)
        lean = int((1 - f) * 10) * (-1 if flip else 1)
        for xx in range(x - hw + lean, x + hw + lean):
            c = Q["t1"]
            if xx <= x - hw + lean + 1:
                c = Q["t3"]
            elif xx >= x + hw + lean - 2:
                c = Q["t0"]
            elif rnd.random() < 0.1:
                c = Q["t2"]
            cv.px(xx, yy, c)
    for (dx, ln) in ((-1, 36), (1, 40), (-1, 22), (1, 26)):
        bx, by = x + (10 if not flip else -10), top + 34
        for k in range(ln):
            for w_ in (-1, 0, 1):
                cv.px(int(bx) + w_, int(by), Q["t1"] if w_ < 1 else Q["t0"])
            bx += dx * (1 if not flip else 1)
            by -= 0.6
    pal = [Q["c0"], Q["c1"], Q["c2"], Q["c3"], Q["c4"], Q["c5"]]
    for k in range(4):
        clumps(cv, x + rnd.randint(-spread // 2, spread // 2), top + 10 + k * 7, spread * 0.6, 18, 60, pal,
               seed=seed * 10 + k, rmin=4, rmax=8)


def stone_wall(cv, y0, y1):
    rnd = random.Random(12)
    cv.rect(0, y0, W, y1 - y0, Q["s1"])
    for row, yy in enumerate(range(y0 + 4, y1, 7)):
        off = rnd.randrange(12)
        xx = -off
        while xx < W:
            bw = rnd.choice((12, 14, 16, 18))
            c = rnd.choice((Q["s2"], Q["s2"], Q["s3"], Q["s1"]))
            cv.rect(xx + 1, yy + 1, bw - 2, 5, c)
            cv.hl(xx + 1, yy + 1, bw - 2, Q["s3"] if c != Q["s3"] else Q["s4"])
            cv.vl(xx + 1, yy + 1, 5, Q["s3"] if c != Q["s3"] else Q["s4"])
            cv.hl(xx + 1, yy + 6, bw - 2, Q["s0"])
            xx += bw
    # coping stones on top
    cv.rect(0, y0, W, 4, Q["s3"])
    cv.hl(0, y0, W, Q["s4"])
    cv.hl(0, y0 + 3, W, Q["s1"])
    for xx in range(0, W, 20):
        cv.vl(xx, y0, 4, Q["s1"])
    cv.hl(0, y0 - 1, W, Q["ol"])
    # moss and ivy with little flowers
    for x in range(0, W, 2):
        if rnd.random() < 0.3:
            cv.px(x, y0 - 2, Q["mg2"])
            cv.px(x + 1, y0 - 1, Q["mg3"])
    for x in list(range(4, 120, 13)) + list(range(368, 476, 11)):
        ln = rnd.randint(6, 22)
        xx = x
        for j in range(ln):
            cv.px(xx, y0 + j, Q["mg1"])
            if j % 2 == 0:
                cv.px(xx - 1, y0 + j, Q["mg2"])
                cv.px(xx + 1, y0 + j + 1, Q["mg3"] if rnd.random() < 0.5 else Q["mg2"])
            if rnd.random() < 0.12:
                cv.px(xx + 1, y0 + j, Q["c4"])
                cv.px(xx + 2, y0 + j, Q["c2"])
            if rnd.random() < 0.25:
                xx += rnd.choice((-1, 1))


def sidewalk(cv, y0):
    cv.rect(0, y0, W, H - y0, Q["sd2"])
    rnd = random.Random(14)
    for row, yy in enumerate(range(y0 + 2, H - 8, 7)):
        off = (row % 2) * 10
        for xx in range(-off, W, 20):
            c = rnd.choice((Q["sd2"], Q["sd2"], Q["sd3"], Q["sd1"]))
            cv.rect(xx + 1, yy + 1, 18, 5, c)
            cv.hl(xx + 1, yy + 1, 18, Q["sd3"])
            cv.hl(xx + 1, yy + 6, 18, Q["sd0"])
    cv.hl(0, y0, W, Q["sd0"])
    cv.hl(0, y0 + 1, W, Q["sd3"])
    # curb + road
    cv.rect(0, H - 8, W, 3, Q["sd1"])
    cv.hl(0, H - 8, W, Q["sd3"])
    cv.rect(0, H - 5, W, 5, Q["road"])
    cv.hl(0, H - 5, W, Q["ol"])
    # fallen petals
    for _ in range(80):
        x, y = rnd.randrange(W), rnd.randrange(y0 + 2, H - 6)
        cv.px(x, y, Q["c3"] if rnd.random() < 0.6 else Q["c4"])


def window(cv, x, y, w, h):
    cv.rect(x - 2, y - 2, w + 4, h + 4, Q["pl3"])
    ol_rect(cv, x - 2, y - 2, w + 4, h + 4)
    ramp(cv, x, y, w, h, [Q["gl2"], Q["gl1"], Q["gl0"]])
    cv.vl(x + w // 2, y, h, Q["pl3"])
    cv.hl(x, y + h // 2, w, Q["pl3"])
    for k in range(4):
        cv.px(x + 1 + k, y + 4 - k, Q["gl3"])
        cv.px(x + w // 2 + 2 + k, y + h // 2 + 4 - k, Q["gl3"])
    # shutters
    for sx in (x - 7, x + w + 2):
        cv.rect(sx, y - 2, 5, h + 4, Q["mg1"])
        for yy in range(y, y + h + 2, 2):
            cv.hl(sx + 1, yy, 3, Q["mg0"])
        ol_rect(cv, sx, y - 2, 5, h + 4)


def flower_box(cv, x, y, w, seed):
    rnd = random.Random(seed)
    cv.rect(x, y, w, 5, Q["wd2"])
    cv.hl(x, y, w, Q["wd4"])
    cv.hl(x, y + 4, w, Q["wd1"])
    ol_rect(cv, x, y, w, 5)
    for xx in range(x, x + w):
        for j in range(rnd.randint(2, 4)):
            cv.px(xx, y - 1 - j, Q["j2"] if j < 2 else Q["j3"])
        if rnd.random() < 0.45:
            cv.px(xx, y - 3 - rnd.randint(0, 2), rnd.choice([Q["c4"], Q["mb2"], hexc("#f6d24c"), Q["c2"], Q["pl3"]]))


def pot(cv, x, y, seed, w=10):
    rnd = random.Random(seed)
    cv.rect(x, y, w, 8, Q["rr2"])
    cv.rect(x - 1, y, w + 2, 2, Q["rr3"])
    cv.vl(x + w - 2, y + 2, 6, Q["rr1"])
    cv.vl(x + 1, y + 2, 6, Q["rr4"])
    ol_rect(cv, x - 1, y, w + 2, 8)
    clumps(cv, x + w // 2, y - 5, w * 0.6, 4, 7, [Q["j0"], Q["j1"], Q["j2"], Q["j3"], Q["j4"]], seed=seed,
           rmin=2, rmax=4)
    for _ in range(4):
        cv.px(x + rnd.randrange(w), y - rnd.randint(4, 9), rnd.choice([Q["pl3"], hexc("#f6d24c"), Q["c3"]]))


def bicycle(cv, x, y):
    # wheels
    for wx in (x, x + 26):
        for a in range(48):
            ang = a / 48 * math.tau
            cv.px(int(wx + math.cos(ang) * 8), int(y + math.sin(ang) * 8), Q["ol"])
            cv.px(int(wx + math.cos(ang) * 7), int(y + math.sin(ang) * 7), Q["s1"])
        for a in range(6):
            ang = a / 6 * math.tau
            for r in range(1, 7):
                if r % 2:
                    cv.px(int(wx + math.cos(ang) * r), int(y + math.sin(ang) * r), Q["s3"])
        cv.px(wx, y, Q["s4"])
    # frame
    red = Q["mb1"]
    pts = [((x, y), (x + 10, y - 12)), ((x + 10, y - 12), (x + 22, y - 12)), ((x + 22, y - 12), (x + 26, y)),
           ((x + 10, y - 12), (x + 13, y)), ((x + 13, y), (x, y)), ((x + 13, y), (x + 22, y - 12)),
           ((x + 22, y - 12), (x + 21, y - 17))]
    for (a, b) in pts:
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        for i in range(n + 1):
            px_ = a[0] + (b[0] - a[0]) * i / n
            py = a[1] + (b[1] - a[1]) * i / n
            cv.px(int(px_), int(py), red)
            cv.px(int(px_), int(py) + 1, Q["mb0"])
    cv.rect(x + 6, y - 16, 7, 2, Q["wd1"])  # seat
    cv.hl(x + 18, y - 18, 7, Q["s0"])     # handlebar
    # basket with flowers
    cv.rect(x + 23, y - 20, 9, 6, Q["wd3"])
    for xx in range(x + 23, x + 32, 2):
        cv.vl(xx, y - 20, 6, Q["wd2"])
    ol_rect(cv, x + 23, y - 20, 9, 6)
    for k in range(5):
        cv.px(x + 24 + k * 2, y - 21 - (k % 2), [Q["c3"], hexc("#f6d24c"), Q["pl3"], Q["c2"], Q["mb2"]][k])


# ------------------------------------------------------------------ the storefront

BX, BW = 122, 236          # building x, width
ROOF_Y, FACADE_Y, GROUND = 46, 80, 156


def storefront(cv):
    x0, x1 = BX, BX + BW
    cx = (x0 + x1) // 2
    # facade
    cv.rect(x0, FACADE_Y, BW, GROUND - FACADE_Y, Q["pl2"])
    rnd = random.Random(2)
    for yy in range(FACADE_Y, GROUND):
        for xx in range(x0, x1):
            r = rnd.random()
            if r < 0.04:
                cv.px(xx, yy, Q["pl1"])
            elif r > 0.985:
                cv.px(xx, yy, Q["pl3"])
    cv.vl(x0, FACADE_Y, GROUND - FACADE_Y, Q["pl3"])
    cv.vl(x1 - 1, FACADE_Y, GROUND - FACADE_Y, Q["pl1"])
    # timber corner posts
    for px_ in (x0, x1 - 4):
        cv.rect(px_, FACADE_Y, 4, GROUND - FACADE_Y, Q["wd2"])
        cv.vl(px_, FACADE_Y, GROUND - FACADE_Y, Q["wd3"])
    # stone plinth
    cv.rect(x0, GROUND - 6, BW, 6, Q["s2"])
    for xx in range(x0, x1, 9):
        cv.vl(xx, GROUND - 6, 6, Q["s1"])
    cv.hl(x0, GROUND - 6, BW, Q["s3"])
    ol_rect(cv, x0, FACADE_Y, BW, GROUND - FACADE_Y)
    # shadow under the eaves
    for xx in range(x0, x1):
        cv.px(xx, FACADE_Y, Q["pl0"])
        if xx % 2 == 0:
            cv.px(xx, FACADE_Y + 1, Q["pl1"])

    # roof: tiled, with a central gable
    for k in range(ROOF_Y, FACADE_Y):
        f = (k - ROOF_Y) / (FACADE_Y - ROOF_Y)
        lx = int(x0 + 8 - f * 16)
        rx = int(x1 - 8 + f * 16)
        cv.hl(lx, k, rx - lx, Q["rr2"])
    for row, yy in enumerate(range(ROOF_Y + 2, FACADE_Y, 5)):
        f = (yy - ROOF_Y) / (FACADE_Y - ROOF_Y)
        lx = int(x0 + 8 - f * 16)
        rx = int(x1 - 8 + f * 16)
        cv.hl(lx, yy, rx - lx, Q["rr3"])
        cv.hl(lx, yy + 3, rx - lx, Q["rr1"])
        for xx in range(lx + (row % 2) * 4, rx, 8):
            cv.vl(xx, yy + 1, 3, Q["rr1"])
            cv.px(xx + 1, yy + 1, Q["rr4"])
    for k in range(ROOF_Y, FACADE_Y):
        f = (k - ROOF_Y) / (FACADE_Y - ROOF_Y)
        cv.px(int(x0 + 8 - f * 16) - 1, k, Q["ol"])
        cv.px(int(x1 - 8 + f * 16), k, Q["ol"])
    cv.rect(x0 + 6, ROOF_Y - 2, BW - 12, 3, Q["rr1"])
    cv.hl(x0 + 6, ROOF_Y - 2, BW - 12, Q["rr3"])
    cv.hl(x0 + 6, ROOF_Y - 3, BW - 12, Q["ol"])
    cv.rect(x0 - 10, FACADE_Y - 2, BW + 20, 3, Q["rr0"])
    cv.hl(x0 - 10, FACADE_Y + 1, BW + 20, Q["ol"])
    # chimney
    chx = x1 - 50
    cv.rect(chx, ROOF_Y - 18, 12, 20, Q["rr1"])
    for yy in range(ROOF_Y - 16, ROOF_Y + 2, 4):
        cv.hl(chx, yy, 12, Q["rr0"])
    cv.vl(chx, ROOF_Y - 18, 20, Q["rr3"])
    cv.rect(chx - 2, ROOF_Y - 21, 16, 3, Q["s2"])
    cv.hl(chx - 2, ROOF_Y - 21, 16, Q["s3"])
    ol_rect(cv, chx - 2, ROOF_Y - 21, 16, 3)
    ol_rect(cv, chx, ROOF_Y - 18, 12, 20)
    # gable with a clock
    gy0 = ROOF_Y - 26
    for k in range(gy0, FACADE_Y - 30):
        f = (k - gy0) / (FACADE_Y - 30 - gy0)
        half = int(4 + f * 34)
        cv.hl(cx - half, k, half * 2, Q["pl2"])
        cv.px(cx - half - 1, k, Q["rr1"]); cv.px(cx - half - 2, k, Q["rr2"]); cv.px(cx - half - 3, k, Q["ol"])
        cv.px(cx + half, k, Q["rr1"]); cv.px(cx + half + 1, k, Q["rr2"]); cv.px(cx + half + 2, k, Q["ol"])
    cv.rect(cx - 3, gy0 - 3, 6, 3, Q["rr2"]); ol_rect(cv, cx - 3, gy0 - 3, 6, 3)
    # gable base trim
    cv.rect(cx - 40, FACADE_Y - 31, 80, 2, Q["wd2"])
    cv.hl(cx - 40, FACADE_Y - 32, 80, Q["ol"])

    # --- the name sign
    tw = text_width(NAME, font="big", scale=2, spacing=1)
    sw = tw + 26
    sx = cx - sw // 2
    sy = FACADE_Y + 5
    sh = 32
    cv.rect(sx - 3, sy - 3, sw + 6, sh + 6, Q["rr2"])
    cv.hl(sx - 3, sy - 3, sw + 6, Q["rr3"])
    cv.hl(sx - 3, sy + sh + 2, sw + 6, Q["rr0"])
    ol_rect(cv, sx - 3, sy - 3, sw + 6, sh + 6)
    cv.rect(sx, sy, sw, sh, Q["pl3"])
    cv.hl(sx, sy + sh - 1, sw, Q["pl1"])
    cv.vl(sx + sw - 1, sy, sh, Q["pl1"])
    ol_rect(cv, sx, sy, sw, sh, Q["rr1"])
    # name: deep red letters with a soft drop shadow
    tx = cx - tw // 2
    cv.text(tx + 1, sy + 5, NAME, Q["pl0"], font="big", scale=2, spacing=1)
    cv.text(tx, sy + 4, NAME, Q["rr1"], font="big", scale=2, spacing=1)
    # small line
    sw2 = text_width(SUB)
    cv.text(cx - sw2 // 2, sy + 22, SUB, Q["wd1"])
    # little leaf flourishes either side of the small line
    for fx_ in (cx - sw2 // 2 - 10, cx + sw2 // 2 + 4):
        cv.px(fx_, sy + 24, Q["mg2"]); cv.px(fx_ + 1, sy + 23, Q["mg3"]); cv.px(fx_ + 2, sy + 24, Q["mg2"])
        cv.px(fx_ + 3, sy + 25, Q["mg1"]); cv.px(fx_ + 4, sy + 24, Q["mg2"])
    # brackets holding the sign
    for bx in (sx + 12, sx + sw - 14):
        cv.rect(bx, sy - 7, 2, 4, Q["s0"])

    # --- ground floor
    dy = sy + sh + 10
    # door with a red awning
    dw, dh = 22, GROUND - 6 - dy - 4
    ddx = cx - dw // 2
    cv.rect(ddx - 3, dy + 2, dw + 6, dh + 4, Q["wd1"])
    ol_rect(cv, ddx - 3, dy + 2, dw + 6, dh + 4)
    cv.rect(ddx, dy + 5, dw, dh + 1, Q["wd2"])
    for xx in range(ddx + 3, ddx + dw, 4):
        cv.vl(xx, dy + 13, dh - 8, Q["wd1"])
    cv.rect(ddx + 4, dy + 7, dw - 8, 6, Q["gl1"])
    cv.vl(cx, dy + 7, 6, Q["wd2"])
    cv.px(ddx + 5, dy + 8, Q["gl3"])
    cv.rect(ddx + dw - 5, dy + 5 + dh // 2, 2, 2, Q["gold"])
    # awning
    ax, aw = ddx - 8, dw + 16
    for k in range(6):
        cv.hl(ax - k // 2, dy - 4 + k, aw + k, Q["mb1"] if k % 2 == 0 else Q["mb2"])
    for xx in range(ax - 3, ax + aw + 3, 4):
        cv.px(xx, dy + 2, Q["mb0"])
        cv.px(xx + 1, dy + 2, Q["mb0"])
    cv.hl(ax, dy - 5, aw, Q["ol"])
    # steps
    cv.rect(ddx - 6, GROUND - 2, dw + 12, 3, Q["s3"])
    cv.hl(ddx - 6, GROUND - 2, dw + 12, Q["s4"])
    ol_rect(cv, ddx - 6, GROUND - 2, dw + 12, 3)
    # windows + flower boxes
    for wx in (x0 + 22, x1 - 22 - 34):
        window(cv, wx, dy + 2, 34, 22)
        flower_box(cv, wx - 4, dy + 28, 42, wx)
    # wall lanterns
    for lx in (ddx - 14, ddx + dw + 11):
        cv.rect(lx, dy + 6, 5, 7, Q["li"])
        ol_rect(cv, lx, dy + 6, 5, 7)
        cv.rect(lx, dy + 4, 5, 2, Q["s0"])
        cv.hl(lx + 1, dy + 13, 3, Q["s0"])
    # notice on the wall
    nx = x1 - 22 - 34 - 18
    cv.rect(nx, dy + 8, 10, 13, Q["pl3"])
    ol_rect(cv, nx, dy + 8, 10, 13, Q["wd1"])
    for k in range(4):
        cv.hl(nx + 2, dy + 10 + k * 3, 6, Q["s2"])
    cv.px(nx + 4, dy + 8, Q["mb1"])


def mailbox(cv, x, y):
    cv.rect(x, y, 16, 30, Q["mb1"])
    cv.vl(x + 1, y, 30, Q["mb3"])
    cv.vl(x + 14, y, 30, Q["mb0"])
    cv.rect(x - 2, y - 4, 20, 5, Q["mb2"])
    cv.hl(x - 2, y - 4, 20, Q["mb3"])
    ol_rect(cv, x - 2, y - 4, 20, 5)
    cv.rect(x + 3, y + 5, 10, 2, Q["ol"])
    cv.rect(x + 3, y + 10, 10, 9, Q["mb0"])
    cv.text(x + 3, y + 12, "AI", Q["pl3"])
    cv.rect(x - 1, y + 30, 18, 3, Q["s1"])
    ol_rect(cv, x, y, 16, 30)


KEY = (1, 2, 3)


def build():
    back = Canvas(W, H)
    sky(back)
    far_cliffs(back)
    near_cliffs(back)
    front = Canvas(W, H, KEY)
    cherry_tree(front, 38, 128, -6, 120, 3)
    cherry_tree(front, 446, 128, -10, 110, 9, flip=True)
    stone_wall(front, 118, 156)
    storefront(front)
    sidewalk(front, 156)
    mailbox(front, 392, 124)
    bicycle(front, 70, 148)
    pot(front, 106, 147, 1)
    pot(front, 364, 147, 2)
    pot(front, 440, 147, 3, w=14)
    mask = np.any(front.a != KEY, axis=2)
    return back, front, mask


def sitting_cat(t):
    s = Spr()
    wht, org, blk = hexc("#f7f1e6"), hexc("#e59a4a"), hexc("#3a2e2e")
    s.rect(-4, -8, 8, 8, wht)          # body
    s.rect(-4, -8, 3, 4, org)
    s.rect(2, -5, 2, 3, blk)
    s.rect(-3, -14, 7, 6, wht)         # head
    s.rect(-3, -14, 3, 3, org)
    s.rect(2, -14, 2, 2, blk)
    s.px(-3, -15, org); s.px(3, -15, blk)  # ears
    blink = (t % 48) in (30, 31, 32)
    if not blink:
        s.px(-1, -11, blk); s.px(2, -11, blk)
    else:
        s.hl(-2, -11, 2, blk); s.hl(1, -11, 2, blk)
    s.px(0, -10, hexc("#e58aa0"))
    # tail swish
    sw = [0, 1, 2, 1][(t // 6) % 4]
    for k in range(5):
        s.px(5 + k // 2, -1 - k - (sw if k > 2 else 0) + 0, org if k > 2 else wht)
    s.outline(Q["ol"])
    return s


def small_bird(t):
    s = Spr()
    br, br2, bel = hexc("#8a5a3c"), hexc("#5e3a26"), hexc("#f0dcc0")
    hop = 1 if (t // 8) % 6 == 0 else 0
    s.rect(-3, -4 - hop, 6, 4, br)
    s.rect(-2, -2 - hop, 4, 2, bel)
    s.rect(1, -6 - hop, 3, 3, br)
    s.px(3, -5 - hop, Q["ol"])
    s.px(4, -5 - hop, hexc("#f1b62c"))
    s.px(-4, -4 - hop, br2); s.px(-5, -5 - hop, br2)
    s.outline(Q["ol"])
    return s


def frame(back, front, mask, t):
    cv = back.copy()
    waterfall(cv, 100, 66, 122, 9, t, 1)
    waterfall(cv, 372, 74, 122, 12, t, 2)
    waterfall(cv, 410, 66, 122, 5, t, 3)
    cv.a[mask] = front.a[mask]
    cx = BX + BW // 2
    # chimney smoke
    chx = BX + BW - 50 + 6
    for k in range(4):
        ph = (t + k * 12) % 48
        yy = ROOF_Y - 22 - ph // 3
        xx = chx + int(math.sin(ph / 6 + k) * 2) + ph // 10
        sz = 4 if ph < 16 else (3 if ph < 32 else 2)
        cv.rect(xx - sz // 2, yy - sz // 2, sz, sz, Q["cw3"] if ph < 24 else Q["cw2"])
    # clock in the gable, minute hand sweeping
    gy = ROOF_Y - 8
    cv.ellipse(cx, gy, 7, 7, Q["wd2"])
    cv.ellipse(cx, gy, 6, 6, Q["pl3"])
    for k in range(12):
        a = k / 12 * math.tau
        cv.px(int(round(cx + math.cos(a) * 5)), int(round(gy + math.sin(a) * 5)), Q["s1"])
    a = t / NF * math.tau - math.pi / 2
    for r in range(5):
        cv.px(int(round(cx + math.cos(a) * r)), int(round(gy + math.sin(a) * r)), Q["ol"])
    for r in range(3):
        cv.px(cx + r, gy, Q["rr1"]) if False else cv.px(cx, gy - r, Q["rr1"])
    cv.px(cx, gy, Q["gold"])
    # lanterns flicker
    tw = text_width(NAME, font="big", scale=2, spacing=1)
    dy = FACADE_Y + 5 + 32 + 10
    for i, lx in enumerate((cx - 11 - 14, cx + 11 + 11)):
        on = (t // 5 + i) % 5 != 0
        cv.rect(lx + 1, dy + 7, 3, 5, Q["li"] if on else Q["li2"])
        cv.px(lx + 2, dy + 8, Q["pl3"])
    # light glint sweeping across the sign
    gx = (t * 6) % 360 - 40
    sx = cx - (tw + 26) // 2
    for k in range(3):
        xx = sx + gx + k
        if sx <= xx < sx + tw + 26:
            for yy in range(FACADE_Y + 5, FACADE_Y + 5 + 3):
                if cv.get(xx + (yy - FACADE_Y - 5), yy) == Q["pl3"]:
                    cv.px(xx + (yy - FACADE_Y - 5), yy, (255, 255, 255))
    # cat on the wall, bird on the branch
    sitting_cat(t).blit(cv, 92, 117)
    small_bird(t).blit(cv, 424, 34)
    if (t // 8) % 6 in (1, 2):
        cv.text(428, 22 - (t // 4) % 3, "^", Q["pl3"])
    # Budi posts a letter in the mailbox
    u = t % 48
    bx = 400
    by = 116 if u < 20 else 116 - min(6, (u - 20))
    b = budi(t, carry="white" if u < 22 else None)
    b.blit(cv, bx, by)
    # Suraj by the bicycle, waving
    me = person("down", 0)
    up = (t // 8) % 2
    me.blit(cv, 116, 156)
    arm = Spr()
    arm.rect(5, -12 - up, 1, 4, SC["navy2"])
    arm.rect(5, -14 - up, 2, 2, SC["skin"])
    arm.outline()
    arm.blit(cv, 116, 156)
    # petals drifting down
    rnd = random.Random(2)
    for k in range(46):
        x0 = rnd.randrange(-40, W)
        ph = rnd.randrange(NF)
        u = (t + ph) % NF
        y = -4 + u * (H + 8) / NF
        x = x0 + math.sin((u + k * 7) / 8) * 5 + u * 0.4
        x = int(x) % W
        col = Q["c3"] if k % 3 else Q["c4"]
        cv.px(x, int(y), col)
        if (u // 3) % 2:
            cv.px(x + 1, int(y), Q["c2"])
    return cv.a.copy()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "nameplate2.gif"
    back, front, mask = build()
    frames = [frame(back, front, mask, t) for t in range(NF)]
    frames = quantize_all(frames)
    if "--png" in sys.argv:
        pre = sys.argv[sys.argv.index("--png") + 1]
        for ti in (0, 40):
            Image.fromarray(np.repeat(np.repeat(frames[ti], 2, 0), 2, 1)).save(f"{pre}_{ti}.png")
    if "--nogif" not in sys.argv:
        print(save_gif(frames, out, delay_ms=80, scale=2))


if __name__ == "__main__":
    main()
