"""draws the last year of contributions as a pixel night sky, one star per day.
quiet days stay as faint dots, busy days burn gold. runs in the profile action:
  GITHUB_TOKEN=... python3 pixel_contrib.py <user> <out.gif>
needs pillow and numpy, nothing else (the lettering is drawn by hand below)."""
import datetime as dt
import json, math, os, random, sys, urllib.request
import numpy as np
from PIL import Image, ImageDraw

W, H, K = 300, 80, 4
N, MS = 96, 80


def hexc(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


C = {k: hexc(v) for k, v in dict(
    s0='#121A66', s1='#18228A', s2='#1F2FAA', s3='#2438C8', s4='#2F49D6', s5='#4260E0',
    far='#2A3CB4', mid='#1A2690', near='#121B6C', fg='#0B1150',
    dim='#2E44C4', l1='#93A2FF', l2='#C9D0FF', l3='#FFE58C', l4='#FFD34E', glow='#FFD27A',
    txt='#C9D0FF', txt2='#8C9BF0', gold='#FFD34E', white='#FFFFFF').items()}

# a 3x5 hand font, caps and digits
G = {' ': '.' * 15}
for _line in '''A .#. #.# ### #.# #.#
B ##. #.# ##. #.# ##.
C .## #.. #.. #.. .##
D ##. #.# #.# #.# ##.
E ### #.. ##. #.. ###
F ### #.. ##. #.. #..
G .## #.. #.# #.# .##
H #.# #.# ### #.# #.#
I ### .#. .#. .#. ###
J ..# ..# ..# #.# .#.
K #.# #.# ##. #.# #.#
L #.. #.. #.. #.. ###
M #.# ### ### #.# #.#
N ##. #.# #.# #.# #.#
O .#. #.# #.# #.# .#.
P ##. #.# ##. #.. #..
Q .#. #.# #.# ##. .##
R ##. #.# ##. #.# #.#
S .## #.. .#. ..# ##.
T ### .#. .#. .#. .#.
U #.# #.# #.# #.# ###
V #.# #.# #.# #.# .#.
W #.# #.# ### ### #.#
X #.# #.# .#. #.# #.#
Y #.# #.# .#. .#. .#.
Z ### ..# .#. #.. ###
0 ### #.# #.# #.# ###
1 .#. ##. .#. .#. ###
2 ##. ..# .#. #.. ###
3 ##. ..# .#. ..# ##.
4 #.# #.# ### ..# ..#
5 ### #.. ##. ..# ##.
6 .## #.. ### #.# ###
7 ### ..# .#. .#. .#.
8 ### #.# ### #.# ###
9 ### #.# ### ..# ##.
, ... ... ... .#. #..
- ... ... ### ... ...'''.splitlines():
    _k, *_r = _line.split(' ')
    G[_k] = ''.join(_r)


def text(img, x, y, s, col):
    for ch in s.upper():
        g = G.get(ch, G[' '])
        for i, c in enumerate(g):
            if c == '#':
                px = x + i % 3
                py = y + i // 3
                if 0 <= px < W and 0 <= py < H:
                    img.putpixel((px, py), col)
        x += 4
    return x


def text_w(s):
    return len(s) * 4 - 1


# ---------------------------------------------------------------- data
def fetch(user, token):
    q = {'query': 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions '
                  'weeks{contributionDays{date contributionCount contributionLevel}}}}}}', 'variables': {'u': user}}
    req = urllib.request.Request('https://api.github.com/graphql', data=json.dumps(q).encode(),
                                 headers={'Authorization': f'bearer {token}', 'Content-Type': 'application/json'})
    cal = json.load(urllib.request.urlopen(req, timeout=30))['data']['user']['contributionsCollection'][
        'contributionCalendar']
    lv = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}
    days = [(d['date'], lv[d['contributionLevel']]) for w in cal['weeks'] for d in w['contributionDays']]
    return days, cal['totalContributions']


# ---------------------------------------------------------------- picture
GX, GY, P = 22, 16, 5


def ridge(x, base, amp, f1, f2, ph):
    return int(base + amp * math.sin(x / f1 + ph) + amp * .5 * math.sin(x / f2 + ph * 2))


def cells(days):
    """(col,row,level,date) with sunday as row 0, like github"""
    first = dt.date.fromisoformat(days[0][0])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    out = []
    for d, l in days:
        dd = dt.date.fromisoformat(d)
        k = (dd - start).days
        out.append((k // 7, k % 7, l, dd))
    return out


def base(cl, total, rng):
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    bands = [(0, C['s0']), (12, C['s1']), (26, C['s2']), (40, C['s3']), (52, C['s4']), (60, C['s5'])]
    for i, (y0, c) in enumerate(bands):
        y1 = bands[i + 1][0] if i + 1 < len(bands) else H
        d.rectangle([0, y0, W, y1], fill=c)
        if i:
            for x in range(0, W, 2):
                im.putpixel((x, y0), bands[i - 1][1])
            for x in range(1, W, 4):
                im.putpixel((x, y0 + 1), bands[i - 1][1])
    # month names over the first column that starts each month
    seen = set()
    last_x = -99
    for col, row, l, dd in cl:
        key = (dd.year, dd.month)
        if dd.day <= 7 and row == 0 and key not in seen:
            seen.add(key)
            x = GX + col * P
            if x - last_x >= 18 and x + 11 < W:
                text(im, x, 7, dd.strftime('%b'), C['txt2'])
                last_x = x
    for r, s in ((1, 'MON'), (3, 'WED'), (5, 'FRI')):
        text(im, 6, GY + r * P, s, C['txt2'])
    # hills under the sky
    for x in range(W):
        y = ridge(x, 59, 2.2, 23, 9, .4)
        d.line([x, y, x, H], fill=C['far'])
    for x in range(W):
        y = ridge(x, 64, 2.6, 31, 12, 1.7)
        d.line([x, y, x, H], fill=C['mid'])
    for x in range(W):
        y = ridge(x, 70, 1.8, 19, 41, 2.9)
        d.line([x, y, x, H], fill=C['near'])
    for x in (12, 19, 70, 76, 130, 137, 196, 240, 247, 286):
        y = ridge(x, 64, 2.6, 31, 12, 1.7)
        for i in range(6):
            w = (6 - i) // 2
            d.line([x - w, y - i - 1, x + w, y - i - 1], fill=C['near'])
    # total and legend on the near hill
    tx = text(im, 6, 73, f'{total:,}', C['gold'])
    text(im, tx + 2, 73, 'CONTRIBUTIONS IN THE LAST YEAR', C['txt'])
    lx = W - 6 - text_w('MORE')
    text(im, lx, 73, 'MORE', C['txt'])
    lx -= 4 + 5 * 6
    for i in range(5):
        star(im, lx + i * 6 + 1, 72, i, 0, legend=True)
    text(im, lx - 4 - text_w('LESS'), 73, 'LESS', C['txt'])
    return im


def put(im, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        im.putpixel((int(x), int(y)), c)


def star(im, x, y, lvl, tw, legend=False):
    """x,y is the top left of a 4x4 cell. tw 0..1 is how bright the twinkle is right now"""
    if lvl == 0:
        put(im, x + 1, y + 1, C['dim']); put(im, x + 2, y + 2, C['dim'])
        put(im, x + 2, y + 1, mix(C['dim'], C['s2'], .5)); put(im, x + 1, y + 2, mix(C['dim'], C['s2'], .5))
        return
    core = {1: C['l1'], 2: C['l2'], 3: C['l3'], 4: C['l4']}[lvl]
    hi = mix(core, C['white'], .55 + .45 * tw)
    for dx, dy in ((1, 1), (2, 1), (1, 2), (2, 2)):
        put(im, x + dx, y + dy, core)
    put(im, x + 1, y + 1, hi)
    if lvl >= 2:
        arm = mix(core, C['s3'], .25)
        for dx, dy in ((1, 0), (2, 0), (1, 3), (2, 3), (0, 1), (0, 2), (3, 1), (3, 2)):
            put(im, x + dx, y + dy, arm)
    if lvl >= 3 and not legend:
        g = mix(core, C['s3'], .55)
        for dx, dy in ((0, 0), (3, 0), (0, 3), (3, 3)):
            put(im, x + dx, y + dy, g)
    if lvl == 4 and tw > .6 and not legend:
        for dx, dy in ((1, -1), (2, -1), (1, 4), (2, 4), (-1, 1), (-1, 2), (4, 1), (4, 2)):
            put(im, x + dx, y + dy, mix(core, C['s3'], .35))


def render(days, total, out):
    cl = cells(days)
    rng = random.Random(7)
    B = base(cl, total, rng)
    ph = {(c, r): rng.randrange(N) for c, r, _, _ in cl}
    maxcol = max(c for c, _, _, _ in cl)
    frames = []
    for t in range(N):
        im = B.copy()
        # a soft light passes over the year once per loop, left to right
        u = t / N
        sweep = -8 + u * (maxcol + 16)
        for c, r, l, dd in cl:
            x, y = GX + c * P, GY + r * P
            k = (t + ph[(c, r)]) % 48
            tw = max(0.0, 1 - abs(k - 6) / 6) if l else 0
            near = max(0.0, 1 - abs(c - sweep) / 3)
            lvl = l
            if l == 0 and near > .6:
                put(im, x + 1, y + 1, mix(C['dim'], C['l1'], near * .6))
            star(im, x, y, lvl, max(tw, near))
        # today: a small ring that breathes
        c, r, l, dd = cl[-1]
        x, y = GX + c * P, GY + r * P
        if (t // 12) % 2 == 0:
            for dx in range(-1, 5):
                put(im, x + dx, y - 1, C['gold']); put(im, x + dx, y + 4, C['gold'])
            for dy in range(0, 4):
                put(im, x - 1, y + dy, C['gold']); put(im, x + 4, y + dy, C['gold'])
        # a shooting star once per loop
        sv = (t - 40) / 10
        if 0 < sv < 1:
            hx, hy = 120 + sv * 60, 2 + sv * 8
            for i in range(7):
                put(im, hx - i, hy - i * .14, mix(C['white'], C['s1'], i / 7))
        # fireflies along the hills
        rf = random.Random(3)
        for i in range(5):
            bx, by = rf.uniform(10, 290), rf.uniform(63, 69)
            fx = bx + 5 * math.sin(2 * math.pi * t / N * rf.choice([1, 2]) + i)
            fy = by + 1.5 * math.sin(2 * math.pi * t / N * 3 + i)
            if (t + i * 19) % 32 < 16:
                put(im, fx, fy, (220, 255, 150))
        frames.append(im.resize((W * K, H * K), Image.NEAREST))
    save(frames, out)


def save(frames, path):
    picks = [frames[i] for i in range(0, len(frames), max(1, len(frames) // 10))] + [frames[-1]]
    w, h = frames[0].size
    sample = Image.new('RGB', (w, h * len(picks)))
    for i, f in enumerate(picks):
        sample.paste(f, (0, h * i))
    pal = sample.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [np.array(f.quantize(palette=pal, dither=Image.Dither.NONE)) for f in frames]
    pl = pal.getpalette()[:768]
    out = []
    for i, a in enumerate(q):
        b = a.copy() if i == 0 else np.where(a == q[i - 1], 255, a).astype(np.uint8)
        im = Image.fromarray(b, 'P')
        im.putpalette(pl)
        out.append(im)
    out[0].save(path, save_all=True, append_images=out[1:], duration=MS, loop=0, disposal=1, transparency=255,
                optimize=False)


if __name__ == '__main__':
    user, out = sys.argv[1], sys.argv[2]
    try:
        days, total = fetch(user, os.environ['GITHUB_TOKEN'])
    except Exception as e:  # keep yesterday's picture rather than break the run
        print(f'skip contribution graph: {e}', file=sys.stderr)
        sys.exit(0)
    render(days, total, out)
    print(f'{total} contributions, {len(days)} days')
