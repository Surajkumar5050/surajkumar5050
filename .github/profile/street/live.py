"""Live street: draws the street for the current time in India and the current
weather in Odisha, with a pet or two that changes from run to run.

    python live.py out.gif                      # live: IST clock + Open-Meteo weather
    python live.py out.gif --hour 6.5 --weather rain --temp 24 --seed 3 [--png prefix]

Weather kinds: clear, cloudy, fog, rain, storm.
"""
import datetime as dt
import json
import math
import random
import sys
import urllib.request

import numpy as np
from PIL import Image

import street as S
from pixlib import hexc, save_gif
from sprites import Spr

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
CITY = "BHUBANESWAR"
LAT, LON = 20.30, 85.82  # Bhubaneswar, Odisha

PHASES = {
    "night": dict(sky=["#0d1a27", "#122433", "#182e3f", "#20394b", "#294557", "#335265", "#3f6072"],
                  cloud=["#2c3e4b", "#3a4f5d", "#4c6473", "#647e8d"], mt=["#1e313d", "#172833"],
                  amb=(0.62, 0.68, 0.9), lscale=1.2, stars=1.0, water=("#0b2b37", "#3f7f8f"), mix=0.5),
    "dawn": dict(sky=["#2b3a66", "#48508a", "#7a6a9e", "#b986a6", "#e6a39c", "#f4c393", "#fadfa6"],
                 cloud=["#9a7a98", "#c99aa8", "#f0bfb8", "#ffe0d0"], mt=["#7a6f92", "#5e5878"],
                 amb=(0.98, 0.88, 0.9), lscale=0.55, stars=0.2, water=("#3b5f7a", "#ffd9b8"), mix=0.45),
    "day": dict(sky=["#2f86d1", "#3f98da", "#55abe2", "#6dbbe8", "#8ccbee", "#abdaf2", "#cdeaf6"],
                cloud=["#a7cde6", "#c8e3f3", "#eaf7fd", "#ffffff"], mt=["#86abbc", "#6f97a9"],
                amb=(1.06, 1.05, 1.02), lscale=0.12, stars=0.0, water=("#2a8a9e", "#c9f4ff"), mix=0.42),
    "golden": dict(sky=["#3d6fb0", "#6b84b8", "#a596b4", "#d9a3a0", "#f2b48a", "#f8c97f", "#fde0a0"],
                   cloud=["#b48a8e", "#e0a690", "#f7c8a0", "#ffe6c4"], mt=["#a08a9a", "#837487"],
                   amb=(1.08, 0.95, 0.84), lscale=0.45, stars=0.0, water=("#4a6f86", "#ffe2a8"), mix=0.42),
    "dusk": dict(sky=["#1c3343", "#24404f", "#2f5260", "#3f6670", "#557d7f", "#6f948c", "#8fae9f"],
                 cloud=["#6c8f8a", "#88a9a0", "#a7c3b6", "#c8dccb"], mt=["#5a7f7c", "#4a6e6e"],
                 amb=(0.92, 0.96, 1.02), lscale=0.95, stars=0.5, water=("#123643", "#4f8f96"), mix=0.5),
}
KEYS = [(0, "night"), (4.6, "night"), (6.0, "dawn"), (7.0, "dawn"), (8.5, "day"), (16.0, "day"),
        (17.2, "golden"), (17.9, "golden"), (18.8, "dusk"), (19.6, "dusk"), (20.6, "night"), (24.01, "night")]


def lerp_hex(a, b, f):
    A, B = hexc(a), hexc(b)
    return "#%02x%02x%02x" % tuple(int(round(x + (y - x) * f)) for x, y in zip(A, B))


def blend_phase(hour):
    for (h0, p0), (h1, p1) in zip(KEYS, KEYS[1:]):
        if h0 <= hour < h1:
            f = 0 if p0 == p1 else (hour - h0) / (h1 - h0)
            a, b = PHASES[p0], PHASES[p1]
            out = {}
            for k in ("sky", "cloud", "mt"):
                out[k] = [lerp_hex(x, y, f) for x, y in zip(a[k], b[k])]
            for k in ("amb",):
                out[k] = tuple(x + (y - x) * f for x, y in zip(a[k], b[k]))
            for k in ("lscale", "stars", "mix"):
                out[k] = a[k] + (b[k] - a[k]) * f
            out["water"] = tuple(lerp_hex(x, y, f) for x, y in zip(a["water"], b["water"]))
            out["name"] = p0 if f < 0.5 else p1
            return out
    return dict(PHASES["night"], name="night")


WEATHER_GREY = {"cloudy": (0.35, "#8d99a6", "#2a333c"), "fog": (0.45, "#b9c2c6", "#3a4248"),
                "rain": (0.6, "#6f7d8a", "#1f272e"), "storm": (0.78, "#4a5560", "#141a20")}


def configure(hour, weather, temp, label, seed):
    th = blend_phase(hour)
    daylight = th["name"] in ("day", "golden", "dawn")
    grey = WEATHER_GREY.get(weather)
    sky = th["sky"]
    cloud = th["cloud"]
    amb = list(th["amb"])
    if grey:
        f, gday, gnight = grey
        g = gday if daylight else gnight
        sky = [lerp_hex(c, g, f) for c in sky]
        cloud = [lerp_hex(c, lerp_hex(g, "#ffffff", 0.25 if daylight else 0.1), f * 0.8) for c in cloud]
        dim = {"cloudy": 0.93, "fog": 0.95, "rain": 0.82, "storm": 0.7}[weather]
        amb = [a * dim for a in amb]
    for i, c in enumerate(sky):
        S.P["s%d" % i] = hexc(c)
    for i, c in enumerate(cloud):
        S.P["cl%d" % i] = hexc(c)
    S.P["mt0"], S.P["mt1"] = hexc(th["mt"][0]), hexc(th["mt"][1])
    wet = weather in ("rain", "storm")
    S.TH.update({
        "stars": th["stars"] if weather in ("clear", "fog") else 0.0,
        "fireflies": th["name"] in ("night", "dusk") and not wet,
        "moon": th["name"] in ("night", "dusk") and weather in ("clear", "cloudy", "fog"),
        "amb": tuple(amb),
        "lscale": th["lscale"] * (1.15 if wet and daylight else 1.0) + (0.08 if wet else 0),
        "day": th["name"] == "day" and not wet,
        "umbrella": wet,
        "water": th["water"],
        "mix": th["mix"] + (0.12 if wet else 0),
    })
    S.TH["sun"] = None
    if 5.8 <= hour <= 18.3 and weather in ("clear", "cloudy"):
        f = (hour - 5.8) / 12.5
        S.TH["sun"] = (int(30 + f * 420), int(150 - math.sin(f * math.pi) * 120))
    hh, mm = int(hour), int(round((hour % 1) * 60)) % 60
    S.TH["clock"] = (hh, mm)
    tstr = "%dC" % round(temp) if temp is not None else ""
    S.TH["ticker"] = "IST %02d:%02d  %s %s %s  BID 101.24  ASK 101.26  " % (hh, mm, CITY, tstr, label.upper())
    S.TH["weather"] = weather
    S.TH["phase"] = th["name"]
    S.TH["pets"] = pick_pets(seed, th["name"], weather)
    S.HOOKS["sky"] = draw_sky_extras
    S.HOOKS["sprites"] = draw_live_sprites
    S.HOOKS["pixels"] = weather_pixels
    return th


# ------------------------------------------------------------------ sky extras

def draw_sky_extras(cv):
    sun = S.TH.get("sun")
    if sun:
        sx, sy = sun
        low = sy > 100
        core = hexc("#fff3c4") if not low else hexc("#ffd08a")
        ring = hexc("#ffe08a") if not low else hexc("#ffad6a")
        for yy in range(sy - 26, sy + 27):
            for xx in range(sx - 26, sx + 27):
                d = math.hypot(xx - sx, yy - sy)
                if d <= 9:
                    cv.px(xx, yy, core)
                elif d <= 11:
                    cv.px(xx, yy, ring)
                elif d <= 18 and (xx + yy) % 2 == 0:
                    cv.px(xx, yy, S.P["s5"] if not low else S.P["s6"])
                elif d <= 25 and (xx * 3 + yy) % 4 == 0:
                    cv.px(xx, yy, S.P["s5"] if not low else S.P["s6"])
    w = S.TH.get("weather")
    if w in ("cloudy", "rain", "storm", "fog"):
        rnd = random.Random(21)
        n = {"cloudy": 6, "fog": 4, "rain": 10, "storm": 13}[w]
        pal = [S.P["cl0"], S.P["cl0"], S.P["cl1"], S.P["cl2"], S.P["cl3"], S.P["cl3"]]
        for k in range(n):
            cx, cy = rnd.randrange(-20, S.W + 20), rnd.randrange(10, 110 if w != "storm" else 80)
            S.clumps(cv, cx, cy, rnd.randint(50, 90), rnd.randint(8, 14), 34, pal, seed=k * 9 + 1, outline=False,
                     leafy=False, rmin=7, rmax=15)
            for xx in range(cx - 100, cx + 100):
                for yy in range(cy + 6, cy + 22):
                    if cv.get(xx, yy) in (S.P["cl1"], S.P["cl2"], S.P["cl3"]):
                        cv.px(xx, yy, S.P["cl0"] if yy > cy + 10 else S.P["cl1"])


# ------------------------------------------------------------------ pets

PET_POOL = [
    ("dog", lambda ph, w: w != "storm"),
    ("ducks", lambda ph, w: w not in ("storm",)),
    ("owl", lambda ph, w: ph in ("night", "dusk")),
    ("rabbit", lambda ph, w: ph in ("day", "golden", "dawn") and w in ("clear", "cloudy")),
    ("parrot", lambda ph, w: ph in ("day", "golden") and w in ("clear", "cloudy")),
    ("frog", lambda ph, w: w in ("rain", "storm")),
    ("butterflies", lambda ph, w: ph in ("day", "golden") and w == "clear"),
    ("bats", lambda ph, w: ph in ("night", "dusk") and w in ("clear", "cloudy")),
]


def pick_pets(seed, phase, weather):
    rnd = random.Random(seed)
    ok = [name for name, cond in PET_POOL if cond(phase, weather)]
    rnd.shuffle(ok)
    return ok[:2]


def dog(t, facing):
    s = Spr()
    tan, tan2, wht, dk = hexc("#c98a4b"), hexc("#a0663a"), hexc("#f6eee2"), hexc("#3a2620")
    s.rect(-5, -7, 10, 4, tan)
    s.rect(-4, -4, 8, 1, wht)
    s.rect(4, -10, 5, 4, tan)
    s.px(5, -11, tan2); s.px(8, -11, tan2)
    s.px(8, -9, dk); s.rect(9, -8, 2, 2, wht); s.px(10, -8, dk)
    a = (t // 2) % 2
    for lx, ph in ((-4, 0), (-2, 1), (2, 0), (4, 1)):
        s.rect(lx, -3, 1, 3 - (1 if (a + ph) % 2 else 0), tan2)
    s.px(-6, -8, tan); s.px(-7, -9 - a, tan)
    s.outline(S.P["ol"])
    return s.flip() if facing == "left" else s


def duck(t, k):
    s = Spr()
    body, head, beak = hexc("#efe6d6"), hexc("#2f7d4a") if k % 2 == 0 else hexc("#8a6040"), hexc("#f0a23a")
    bob = (t // 6 + k) % 2
    s.ellipse(0, -2 - bob, 4, 2.2, body)
    s.rect(-4, -3 - bob, 2, 1, hexc("#cbbfae"))
    s.rect(2, -6 - bob, 3, 3, head)
    s.px(5, -5 - bob, beak); s.px(6, -5 - bob, beak)
    s.px(4, -5 - bob, S.P["ol"])
    s.outline(S.P["ol"])
    return s


def owl(t):
    s = Spr()
    br, br2, cr = hexc("#7a5a44"), hexc("#5a3f30"), hexc("#e9d8b8")
    s.rect(-3, -9, 7, 9, br)
    s.rect(-2, -5, 5, 4, cr)
    s.px(-3, -10, br2); s.px(3, -10, br2)
    blink = (t % 48) in (10, 11, 12)
    for ex in (-2, 1):
        s.rect(ex, -8, 2, 2, hexc("#ffd23a") if not blink else br2)
        if not blink:
            s.px(ex + (1 if ex > 0 else 0), -7, S.P["ol"])
    s.px(0, -6, hexc("#f0a23a"))
    s.outline(S.P["ol"])
    return s


def rabbit(t):
    s = Spr()
    w, p = hexc("#f4f1ec"), hexc("#f2a6b8")
    hop = [0, 2, 3, 2, 0, 0, 0, 0][(t // 2) % 8]
    s.ellipse(0, -3 - hop, 3.5, 2.5, w)
    s.rect(2, -7 - hop, 3, 3, w)
    s.rect(2, -11 - hop, 1, 4, w); s.rect(4, -11 - hop, 1, 4, w)
    s.px(2, -10 - hop, p)
    s.px(4, -6 - hop, S.P["ol"])
    s.px(-4, -4 - hop, w)
    s.outline(S.P["ol"])
    return s


def parrot(t):
    s = Spr()
    g, r, y = hexc("#3fbf5a"), hexc("#e0443c"), hexc("#f6d24c")
    up = (t // 3) % 2
    s.rect(-3, -2, 6, 3, g)
    s.rect(3, -3, 2, 2, r)
    s.px(5, -2, y)
    s.rect(-6, -1, 3, 1, hexc("#2a64c8"))
    if up:
        s.rect(-2, -5, 3, 3, g)
    else:
        s.rect(-2, 1, 3, 3, g)
    s.outline(S.P["ol"])
    return s


def frog(t):
    s = Spr()
    g, g2 = hexc("#5cbf4a"), hexc("#3a8a36")
    jump = [0, 0, 0, 0, 0, 2, 4, 2][(t // 3) % 8]
    s.rect(-3, -4 - jump, 7, 4, g)
    s.rect(-3, -1 - jump, 7, 1, g2)
    s.px(-2, -5 - jump, g); s.px(2, -5 - jump, g)
    s.px(-2, -4 - jump, S.P["ol"]); s.px(2, -4 - jump, S.P["ol"])
    s.outline(S.P["ol"])
    return s


def draw_live_sprites(cv, t, lights, sprites):
    NF, GY, W = S.NF, S.GY, S.W
    # live clock on the EdSteps tower
    hh, mm = S.TH.get("clock", (21, 30))
    cx, cy = 365, 142
    cv.ellipse(cx, cy, 5, 5, S.P["cr3"])
    for k in range(12):
        a = k / 12 * math.tau
        cv.px(int(round(cx + math.cos(a) * 4)), int(round(cy + math.sin(a) * 4)), S.P["cr1"])
    am = (mm / 60) * math.tau - math.pi / 2
    ah = ((hh % 12) / 12 + mm / 720) * math.tau - math.pi / 2
    for r in range(5):
        cv.px(int(round(cx + math.cos(am) * r * 0.9)), int(round(cy + math.sin(am) * r * 0.9)), S.P["ol"])
    for r in range(3):
        cv.px(int(round(cx + math.cos(ah) * r)), int(round(cy + math.sin(ah) * r)), S.P["rs2"])
    cv.px(cx, cy, S.P["ol"])

    for pet in S.TH.get("pets", []):
        if pet == "dog":
            u = t % NF
            if u < NF // 2:
                x, face = 20 + u * 4.4, "right"
            else:
                x, face = 20 + (NF - u) * 4.4, "left"
            d = dog(t, face)
            sprites.append((GY + 3, lambda cv, d=d, x=int(x): d.blit(cv, x, GY + 3)))
        elif pet == "ducks":
            for k in range(3):
                x = int((60 + k * 14 + t * 2.5) % (W + 60)) - 30
                y = S.WL + 14 + k * 5
                dk = duck(t, k)
                sprites.append((2000 + k, lambda cv, dk=dk, x=x, y=y: None))
                S.TH.setdefault("water_sprites", []).append((dk, x, y))
        elif pet == "owl":
            o = owl(t)
            sprites.append((3, lambda cv, o=o: o.blit(cv, 101, 101)))
        elif pet == "rabbit":
            u = t % 48
            x = 380 + (u if u < 24 else 48 - u) * 1.2
            r = rabbit(t)
            sprites.append((GY + 2, lambda cv, r=r, x=int(x): r.blit(cv, x, GY + 2)))
        elif pet == "parrot":
            u = t % NF
            x = -10 + u * (W + 20) / NF
            y = 90 + math.sin(u / 12) * 10
            pr = parrot(t)
            sprites.append((5, lambda cv, pr=pr, x=int(x), y=int(y): pr.blit(cv, x, y)))
        elif pet == "frog":
            u = t % 48
            x = 200 + (u // 8) * 6 if (t // 48) % 2 == 0 else 236 - (u // 8) * 6
            fr = frog(t)
            sprites.append((GY + 4, lambda cv, fr=fr, x=int(x): fr.blit(cv, x, GY + 4)))
        elif pet == "butterflies":
            for k, col in enumerate(("#f290b3", "#f6d24c", "#74f0ff")):
                a = t / NF * math.tau * (1 + k) + k * 2
                x = int(120 + k * 120 + math.cos(a) * 18)
                y = int(236 + math.sin(a * 2) * 8)
                wing = (t // 2) % 2
                cv.px(x, y, S.P["ol"])
                cv.px(x - 1, y - wing, hexc(col)); cv.px(x + 1, y - wing, hexc(col))
        elif pet == "bats":
            for k in range(4):
                u = (t * 2 + k * 40) % NF
                x = int(-10 + u * (W + 20) / NF)
                y = int(40 + k * 12 + math.sin(u / 5 + k) * 6)
                flap = (t // 2 + k) % 2
                c = hexc("#1a1622")
                cv.px(x, y, c); cv.px(x - 1, y - flap, c); cv.px(x + 1, y - flap, c)
                cv.px(x - 2, y - 1 + flap, c); cv.px(x + 2, y - 1 + flap, c)


# ------------------------------------------------------------------ weather on the finished frame

def weather_pixels(arr, t):
    NF, W, H, WL, GY = S.NF, S.W, S.H, S.WL, S.GY
    w = S.TH.get("weather", "clear")
    out = arr
    # ducks and other things floating on the water go on top of the reflection
    for (dk, x, y) in S.TH.pop("water_sprites", []):
        for (dx, dy), c in dk.p.items():
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and WL < yy < H:
                out[yy, xx] = c
        for dx in range(-6, 7, 2):
            if 0 <= x + dx - 4 < W and y + 1 < H:
                out[y + 1, x + dx - 4] = hexc(S.TH["water"][1])
    if w == "fog":
        fog = np.array(hexc("#c3cbd0") if S.TH["phase"] in ("day", "golden", "dawn") else hexc("#56626b"),
                       np.float32)
        yy = np.arange(H)[:, None]
        xx = np.arange(W)[None, :]
        band = 0.5 + 0.5 * np.sin(xx / 47.0 + yy / 13.0)
        f = (0.28 + 0.27 * band) * np.clip((GY + 10 - yy) / 120, 0.35, 1.0) * (yy < GY + 10)
        out = (out.astype(np.float32) * (1 - f[..., None]) + fog * f[..., None]).astype(np.uint8)
        # a few wisps drifting across, sparse so the GIF stays small
        rnd = random.Random(8)
        for k in range(10):
            y = rnd.randrange(150, GY + 6)
            x0 = int((rnd.randrange(W) + t * W / NF * (1 + k % 2)) % (W + 80)) - 40
            ln = rnd.randint(20, 46)
            for i in range(ln):
                if 0 <= x0 + i < W and (i + k) % 3:
                    out[y, x0 + i] = (fog * 0.6 + out[y, x0 + i] * 0.4).astype(np.uint8)
    if w in ("rain", "storm"):
        rnd = random.Random(5)
        n = 130 if w == "rain" else 170
        col = np.array(hexc("#a9c3d6"), np.uint8)
        col2 = np.array(hexc("#d6e6f0"), np.uint8)
        for k in range(n):
            x0, y0 = rnd.randrange(W + 60), rnd.randrange(H)
            y = (y0 + t * 5) % (H + 20) - 10
            x = int(x0 - y * 0.25) % (W + 60) - 30
            for j in range(4):
                xx, yy = x + (j // 3), y + j
                if 0 <= xx < W and 0 <= yy < H:
                    out[yy, xx] = col if j < 3 else col2
        # splashes on the street, rings on the canal
        for k in range(24):
            ph = (t + k * 8) % 24
            x = (k * 53 + (t // 24) * 17) % W
            if ph < 4:
                for dx in (-1, 1):
                    if 0 <= x + dx < W:
                        out[GY + 4 - ph // 2, x + dx] = col2
            rx, ry = (k * 97 + 13) % W, WL + 6 + (k * 7) % (H - WL - 10)
            rr = (t + k * 5) % 16
            if rr < 10:
                for a in range(0, 360, 30):
                    xx = int(rx + math.cos(math.radians(a)) * rr * 0.8)
                    yy = int(ry + math.sin(math.radians(a)) * rr * 0.3)
                    if 0 <= xx < W and WL < yy < H:
                        out[yy, xx] = col2 if rr < 5 else col
    if w == "storm":
        for (start, dur, bx) in ((40, 4, 140), (130, 3, 360)):
            if start <= t < start + dur:
                k = t - start
                boost = (0.45, 0.22, 0.55, 0.12)[k % 4]
                o = out.astype(np.float32)
                tint = np.array((200, 212, 245), np.float32)
                ramp_ = np.clip((210 - np.arange(H)) / 120, 0.08, 1.0)[:, None, None]
                out = np.clip(o + (tint - o) * boost * ramp_, 0, 255).astype(np.uint8)
                rnd = random.Random(start)
                x, y = bx, 0
                pts = []
                while y < 150:
                    pts.append((x, y))
                    y += rnd.randint(6, 12)
                    x += rnd.randint(-8, 8)
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    n = max(abs(x1 - x0), abs(y1 - y0))
                    for i in range(n + 1):
                        xx = int(x0 + (x1 - x0) * i / n)
                        yy = int(y0 + (y1 - y0) * i / n)
                        for d in (-1, 1):
                            if 0 <= xx + d < W:
                                out[yy, xx + d] = (190, 210, 255)
                        out[yy, xx] = (255, 255, 255)
    return out


# ------------------------------------------------------------------ weather fetch (live mode)

def wmo_kind(code):
    if code in (95, 96, 99):
        return "storm", "storm"
    if 51 <= code <= 67 or 80 <= code <= 82:
        return "rain", "rain" if code not in (51, 53, 55) else "drizzle"
    if code in (45, 48):
        return "fog", "fog"
    if code in (2, 3):
        return "cloudy", "cloudy" if code == 3 else "partly cloudy"
    if 71 <= code <= 77 or 85 <= code <= 86:
        return "cloudy", "snow"
    return "clear", "clear"


def fetch_weather():
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%.2f&longitude=%.2f"
           "&current=temperature_2m,weather_code&timezone=Asia%%2FKolkata" % (LAT, LON))
    with urllib.request.urlopen(url, timeout=20) as r:
        cur = json.load(r)["current"]
    kind, label = wmo_kind(int(cur["weather_code"]))
    return kind, label, float(cur["temperature_2m"])


def main():
    args = sys.argv[1:]
    out = args[0] if args and not args[0].startswith("--") else "street.gif"

    def opt(name, default=None):
        return args[args.index(name) + 1] if name in args else default

    now = dt.datetime.now(IST)
    hour = float(opt("--hour", now.hour + now.minute / 60))
    if "--weather" in args:
        weather = opt("--weather")
        label = {"storm": "thunderstorm"}.get(weather, weather)
        temp = float(opt("--temp", 27))
    else:
        try:
            weather, label, temp = fetch_weather()
        except Exception as e:  # network trouble: keep drawing, just without weather
            print("weather fetch failed:", e)
            weather, label, temp = "clear", "", None
    seed = int(opt("--seed", now.strftime("%Y%m%d%H")))
    th = configure(hour, weather, temp, label, seed)
    print("IST %.2f  phase=%s  weather=%s (%s)  temp=%s  pets=%s" % (hour, th["name"], weather, label, temp,
                                                                     S.TH["pets"]))
    S.LIGHTS.clear()
    base = S.build()
    frames = [S.frame(base, t) for t in range(S.NF)]
    frames = S.quantize_all(frames, extra=(41, 42, 131))
    if "--png" in args:
        pre = opt("--png")
        for ti in (0, 42):
            Image.fromarray(np.repeat(np.repeat(frames[ti], 2, 0), 2, 1)).save(f"{pre}_{ti}.png")
    if "--nogif" not in args:
        print(save_gif(frames, out, delay_ms=90, scale=2))


if __name__ == "__main__":
    main()
