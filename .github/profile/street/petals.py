"""Transparent strips of drifting cherry petals and butterflies that sit between
README sections, as if the name plate's trees keep shedding down the page.
Each strip lower down carries fewer petals.

    python petals.py assets/
"""
import io
import math
import random
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

W = 480
NF = 96
SCALE = 2

PINKS = [(232, 120, 160), (244, 166, 196), (255, 206, 224), (214, 96, 140)]
WINGS = [((242, 144, 179), (196, 82, 128)), ((246, 210, 76), (200, 150, 40)), ((120, 200, 240), (60, 130, 190))]
BODY = (60, 40, 50)

# petal shapes, cycling as the petal tumbles (1 = mid pink, 0 = deep, 2 = light, 3 = highlight)
def _shape(rows):
    out = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                out.append((x, y, {"d": 3, "m": 0, "l": 1, "h": 2}[ch]))
    return out


SHAPES = [_shape(r) for r in (
    [".hl..", "hlmm.", ".lmmd", "..md."],
    ["..hl.", ".hlm.", ".lmm.", ".mmd.", "..d.."],
    [".....", "hllm.", "lmmmd", ".mdd."],
    [".hl..", ".lmm.", "..mmd", "...d."],
)]
PINKS = [(236, 128, 168), (246, 170, 199), (255, 214, 229), (200, 86, 130)]


def butterfly(put, x, y, t, wc, wc2):
    up = (t // 2) % 2 == 0
    for j in range(4):
        put(x, y - 1 + j, BODY)
    put(x - 1, y - 3, BODY); put(x + 1, y - 3, BODY)
    if up:
        for (dx, dy, c) in ((-1, -1, wc), (-2, -2, wc), (-3, -3, wc), (-2, -1, wc), (-3, -2, wc2), (-4, -3, wc),
                            (-1, 0, wc), (-2, 0, wc2), (-1, 1, wc)):
            put(x + dx, y + dy, c); put(x - dx, y + dy, c)
    else:
        for (dx, dy, c) in ((-1, 0, wc), (-2, 0, wc), (-3, 0, wc2), (-4, -1, wc), (-1, 1, wc), (-2, 1, wc2),
                            (-1, 2, wc)):
            put(x + dx, y + dy, c); put(x - dx, y + dy, c)


def strip(h, n_petals, n_butterflies, seed, landing=False):
    rnd = random.Random(seed)
    petals = []
    for k in range(n_petals):
        petals.append(dict(x0=rnd.uniform(0, W), ph=rnd.randrange(NF), sway=rnd.uniform(3, 9),
                           drift=rnd.uniform(0.3, 1.0), col=rnd.randrange(len(PINKS)), sp=rnd.randrange(4)))
    flies = [dict(y=rnd.uniform(8, h - 8), ph=rnd.random() * math.tau, dir=rnd.choice((-1, 1)),
                  wing=WINGS[rnd.randrange(len(WINGS))], speed=rnd.choice((1, 2))) for _ in range(n_butterflies)]
    frames = []
    for t in range(NF):
        a = np.zeros((h, W, 4), np.uint8)

        def put(x, y, c):
            x, y = int(x), int(y)
            if 0 <= x < W and 0 <= y < h:
                a[y, x, :3] = c
                a[y, x, 3] = 255
        for p in petals:
            u = (t + p["ph"]) % NF
            # one full fall through the strip per loop, so the loop is seamless
            y = -4 + u / NF * (h + 8)
            x = (p["x0"] + math.sin((u / NF) * math.tau * 2 + p["ph"]) * p["sway"] + u * p["drift"]) % W
            shape = SHAPES[(p["sp"] + u // 6) % len(SHAPES)]
            for dx, dy, ci in shape:
                put(x + dx, y + dy, PINKS[(p["col"] + ci) % len(PINKS)])
        for f in flies:
            u = t / NF
            x = (u * W * f["speed"] * f["dir"] + f["ph"] * 60) % (W + 20) - 10
            y = f["y"] + math.sin(u * math.tau * 3 + f["ph"]) * 5
            wc, wc2 = f["wing"]
            butterfly(put, x, y, t, wc, wc2)
        if landing:
            # a few petals resting on the bottom edge, fixed in place
            r2 = random.Random(seed + 1)
            for _ in range(12):
                x = r2.randrange(W)
                put(x, h - 2, PINKS[2]); put(x + 1, h - 2, PINKS[1]); put(x + 2, h - 1, PINKS[0])
                put(x, h - 1, PINKS[1]); put(x + 1, h - 1, PINKS[0])
        frames.append(a)
    return frames


def save_transparent_gif(frames, path, delay_ms=80, scale=SCALE):
    """Full frames, transparent background, each frame cleared before the next (disposal 2)."""
    h, w, _ = frames[0].shape
    keys = set()
    for f in frames:
        m = f[:, :, 3] > 0
        rgb = f[m][:, :3]
        keys.update(map(tuple, np.unique(rgb, axis=0)))
    cols = sorted(keys)
    assert len(cols) < 255
    T = 0
    pal = np.zeros((256, 3), np.uint8)
    for i, c in enumerate(cols):
        pal[i + 1] = c
    lut = {c: i + 1 for i, c in enumerate(cols)}
    out = bytearray(b"GIF89a")
    out += struct.pack("<HHBBB", w * scale, h * scale, 0xF7, 0, 0)
    out += pal.tobytes()
    out += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"
    for f in frames:
        idx = np.zeros((h, w), np.uint8)
        ys, xs = np.nonzero(f[:, :, 3])
        for y, x in zip(ys, xs):
            idx[y, x] = lut[tuple(f[y, x, :3])]
        big = np.repeat(np.repeat(idx, scale, 0), scale, 1)
        im = Image.fromarray(big, "P")
        im.putpalette(pal.tobytes())
        buf = io.BytesIO()
        im.save(buf, format="GIF", optimize=False, interlace=False)
        b = buf.getvalue()
        p = 13 + 768
        while b[p] != 0x2C:
            p += 2
            while b[p] != 0:
                p += b[p] + 1
            p += 1
        p += 10
        start = p
        p += 1
        while b[p] != 0:
            p += b[p] + 1
        p += 1
        out += b"\x21\xF9\x04" + bytes([(2 << 2) | 1]) + struct.pack("<H", delay_ms // 10) + bytes([T]) + b"\x00"
        out += b"\x2C" + struct.pack("<HHHHB", 0, 0, w * scale, h * scale, 0)
        out += b[start:p]
    out += b"\x3B"
    Path(path).write_bytes(bytes(out))
    return len(out)


def main():
    outdir = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    specs = [
        ("petals-1.gif", 44, 26, 2, 11, False),   # right under the name plate: the most petals
        ("petals-2.gif", 34, 14, 1, 12, False),
        ("petals-3.gif", 30, 8, 1, 13, False),
        ("petals-4.gif", 28, 4, 1, 14, True),     # last one: a few petals and some resting on the ground
    ]
    for name, h, n, b, seed, land in specs:
        size = save_transparent_gif(strip(h, n, b, seed, land), outdir / name)
        print(name, W * SCALE, "x", h * SCALE, size, "bytes")


if __name__ == "__main__":
    main()
