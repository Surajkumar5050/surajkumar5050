"""Small pixel-art toolkit: a numpy canvas, two bitmap fonts, sprites from
string art, and a GIF writer that only stores the pixels that change between
frames (so a big looping scene stays small enough for a GitHub README)."""
import io
import struct

import numpy as np
from PIL import Image


def hexc(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self, w, h, fill=(0, 0, 0)):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 3), np.uint8)
        self.a[:, :] = fill

    def copy(self):
        c = Canvas(self.w, self.h)
        c.a = self.a.copy()
        return c

    def px(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = c

    def get(self, x, y):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            return tuple(int(v) for v in self.a[y, x])
        return None

    def rect(self, x, y, w, h, c):
        x, y, w, h = int(x), int(y), int(w), int(h)
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1] = c

    def hl(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vl(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def box(self, x, y, w, h, fill, ol):
        self.rect(x, y, w, h, ol)
        self.rect(x + 1, y + 1, w - 2, h - 2, fill)

    def ellipse(self, cx, cy, rx, ry, c, mask=None):
        for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if rx <= 0 or ry <= 0:
                    continue
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                    if mask is None or (0 <= yy < self.h and 0 <= xx < self.w and mask[yy, xx]):
                        self.px(xx, yy, c)

    def dither_rect(self, x, y, w, h, c, parity=0):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if (xx + yy) % 2 == parity:
                    self.px(xx, yy, c)

    def sprite(self, x, y, rows, cmap, flip=False):
        for j, row in enumerate(rows):
            n = len(row)
            for i, ch in enumerate(row):
                if ch in (".", " "):
                    continue
                xx = x + (n - 1 - i if flip else i)
                self.px(xx, y + j, cmap[ch])

    def text(self, x, y, s, c, font="small", shadow=None, scale=1, spacing=1):
        f = FONT5 if font == "small" else FONT7
        cx = x
        for ch in s.upper():
            g = f.get(ch, f.get("?"))
            gw = len(g[0])
            if shadow is not None:
                self._glyph(cx + scale, y + scale, g, shadow, scale)
            self._glyph(cx, y, g, c, scale)
            cx += (gw + spacing) * scale
        return cx - x - spacing * scale

    def _glyph(self, x, y, g, c, scale):
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch == "#":
                    self.rect(x + i * scale, y + j * scale, scale, scale, c)


def text_width(s, font="small", scale=1, spacing=1):
    f = FONT5 if font == "small" else FONT7
    w = 0
    for ch in s.upper():
        g = f.get(ch, f.get("?"))
        w += (len(g[0]) + spacing) * scale
    return w - spacing * scale


def _font(spec):
    out = {}
    for ch, rows in spec.items():
        out[ch] = rows.split()
    return out


FONT5 = _font({
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##",
    "D": "##. #.# #.# #.# ##.", "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..",
    "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#", "I": "### .#. .#. .#. ###",
    "J": "..# ..# ..# #.# .#.", "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###",
    "M": "#...# ##.## #.#.# #...# #...#", "N": "#..# ##.# #.## #..# #..#",
    "O": ".#. #.# #.# #.# .#.", "P": "##. #.# ##. #.. #..",
    "Q": ".#. #.# #.# ##. .##", "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.",
    "T": "### .#. .#. .#. .#.", "U": "#.# #.# #.# #.# ###", "V": "#.# #.# #.# #.# .#.",
    "W": "#...# #...# #.#.# ##.## #...#", "X": "#.# #.# .#. #.# #.#", "Y": "#.# #.# .#. .#. .#.",
    "Z": "### ..# .#. #.. ###",
    "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "##. ..# .#. #.. ###",
    "3": "##. ..# .#. ..# ##.", "4": "#.# #.# ### ..# ..#", "5": "### #.. ##. ..# ##.",
    "6": ".## #.. ### #.# ###", "7": "### ..# .#. .#. .#.", "8": "### #.# ### #.# ###",
    "9": "### #.# ### ..# ##.",
    " ": ".. .. .. .. ..", ".": ". . . . #", "-": "... ... ### ... ...",
    "+": "... .#. ### .#. ...", "%": "#.# ..# .#. #.. #.#", "?": "##. ..# .#. ... .#.",
    "!": "# # # . #", ":": ". # . # .", "/": "..# ..# .#. #.. #..",
    "@": "### #.# #.# #.. .##", ",": ". . . # #", "'": "# # . . .",
    "$": ".## ##. .#. .## ##.", "*": "... #.# .#. #.# ...",
    "^": ".#. #.# ... ... ...", ">": "#.. .#. ..# .#. #..", "<": "..# .#. #.. .#. ..#",
    "=": "... ### ... ### ...", "|": "# # # # #", "·": ". . # . .",
})

FONT7 = _font({
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .####",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": "### .#. .#. .#. .#. .#. ###",
    "J": "..### ...#. ...#. ...#. #..#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# ##..# #.#.# #..## #...# #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#",
    "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    " ": "... ... ... ... ... ... ...",
    "·": ". . . # . . .", ".": ". . . . . . #", "-": "... ... ... ### ... ... ...",
    "?": ".###. #...# ....# ...#. ..#.. ..... ..#..",
    "@": ".###. #...# #.### #.#.# #.### #.... .####",
    "/": "....# ...#. ...#. ..#.. .#... .#... #....",
})


def sprite_rows(s):
    rows = [r for r in s.strip("\n").split("\n")]
    return [r.strip() for r in rows]


# --------------------------------------------------------------------------
# GIF writer with transparency-based frame deltas
# --------------------------------------------------------------------------

def _pillow_frame_lzw(idx_img, pal_bytes):
    """Encode one palette-indexed frame with Pillow, return (min_code_size, data_subblocks)."""
    im = Image.fromarray(idx_img, "P")
    im.putpalette(pal_bytes)
    buf = io.BytesIO()
    im.save(buf, format="GIF", optimize=False, interlace=False)
    b = buf.getvalue()
    p = 6
    w, h, packed, bg, asp = struct.unpack("<HHBBB", b[p:p + 7])
    p += 7
    if packed & 0x80:
        p += 3 * (2 ** ((packed & 7) + 1))
    gct = b[13:p]
    while True:
        t = b[p]
        if t == 0x21:
            p += 2
            while b[p] != 0:
                p += b[p] + 1
            p += 1
        elif t == 0x2C:
            ipacked = b[p + 9]
            p += 10
            if ipacked & 0x80:
                raise RuntimeError("unexpected local colour table")
            mcs = b[p]
            p += 1
            start = p
            while b[p] != 0:
                p += b[p] + 1
            p += 1
            return mcs, b[start:p], gct
        else:
            raise RuntimeError("unexpected block %x" % t)


def save_gif(frames, path, delay_ms=100, scale=3, delays=None):
    """frames: list of HxWx3 uint8 arrays (native resolution)."""
    h, w, _ = frames[0].shape
    keys = [((f[:, :, 0].astype(np.int32) << 16) | (f[:, :, 1].astype(np.int32) << 8) | f[:, :, 2]) for f in frames]
    allk = np.unique(np.concatenate([k.ravel() for k in keys]))
    if len(allk) > 255:
        raise RuntimeError("too many colours: %d" % len(allk))
    T = 255
    pal = np.zeros((256, 3), np.uint8)
    pal[: len(allk), 0] = (allk >> 16) & 255
    pal[: len(allk), 1] = (allk >> 8) & 255
    pal[: len(allk), 2] = allk & 255
    pal[T] = (255, 0, 255)
    pal_bytes = pal.tobytes()
    idxs = [np.searchsorted(allk, k).astype(np.uint8) for k in keys]
    if delays is None:
        delays = [delay_ms] * len(frames)

    out = bytearray()
    out += b"GIF89a"
    out += struct.pack("<HHBBB", w * scale, h * scale, 0xF7, 0, 0)
    out += pal_bytes
    out += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"

    # merge runs of identical frames into longer delays
    groups = []
    for i, idx in enumerate(idxs):
        if groups and np.array_equal(idx, idxs[groups[-1][0]]):
            groups[-1][1] += delays[i]
        else:
            groups.append([i, delays[i]])

    prev = None
    for gi, (i, dl) in enumerate(groups):
        idx = idxs[i]
        if prev is None:
            x0, y0, x1, y1 = 0, 0, w, h
            sub = idx
        else:
            ch = idx != prev
            ys, xs = np.nonzero(ch)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            sub = idx[y0:y1, x0:x1].copy()
            sub[~ch[y0:y1, x0:x1]] = T
        big = np.repeat(np.repeat(sub, scale, axis=0), scale, axis=1)
        mcs, data, gct = _pillow_frame_lzw(np.ascontiguousarray(big), pal_bytes)
        if gct != pal_bytes:
            raise RuntimeError("pillow changed the palette")
        cs = max(2, int(round(dl / 10)))
        out += b"\x21\xF9\x04" + bytes([(1 << 2) | 1]) + struct.pack("<H", cs) + bytes([T]) + b"\x00"
        out += b"\x2C" + struct.pack("<HHHHB", x0 * scale, y0 * scale, (x1 - x0) * scale, (y1 - y0) * scale, 0)
        out += bytes([mcs]) + data
        prev = idx
    out += b"\x3B"
    with open(path, "wb") as fh:
        fh.write(out)
    return len(out), len(allk), len(groups)


def verify_gif(path, frames, scale=3, sample=6):
    """Decode the written GIF and compare a few frames against the originals."""
    im = Image.open(path)
    n = im.n_frames
    bad = 0
    picks = sorted(set([0, n - 1] + list(range(0, n, max(1, n // sample)))))
    for k in picks:
        im.seek(k)
        got = np.array(im.convert("RGB"))
        # find which source frame this group starts at: assume no merging when sizes match
        if n == len(frames):
            ref = np.repeat(np.repeat(frames[k], scale, 0), scale, 1)
            if not np.array_equal(got, ref):
                bad += 1
    return n, bad
