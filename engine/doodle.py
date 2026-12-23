"""Doodle drawing kit: wobbly hand-drawn primitives and ready-made components.

Every scene draws on the STAGE: a 1080 x 1040 canvas (STAGE_W x STAGE_H). The engine places it between
the header and the caption band, so nothing a scene draws can ever sit under the captions or the
Shorts buttons. Read docs/Engine-API.md for how to use this in an episode's scenes.py.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Forgiving shapes: a box whose corners come in the wrong order (a progress bar at 0%, a shrinking box) is drawn
# as an empty/flipped box instead of crashing the whole render.
def _norm_box(xy):
    try:
        if len(xy) == 4 and all(isinstance(v, (int, float)) for v in xy):
            x0, y0, x1, y1 = xy
        elif len(xy) == 2 and all(len(p) == 2 for p in xy):
            (x0, y0), (x1, y1) = xy
        else:
            return xy
    except TypeError:
        return xy
    return [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]


for _name in ("rectangle", "ellipse", "rounded_rectangle", "arc", "chord", "pieslice"):
    _orig = getattr(ImageDraw.ImageDraw, _name, None)
    if _orig and not getattr(_orig, "_forgiving", False):
        def _wrap(self, xy, *a, _o=_orig, **k):
            return _o(self, _norm_box(xy), *a, **k)
        _wrap._forgiving = True
        setattr(ImageDraw.ImageDraw, _name, _wrap)

STAGE_W, STAGE_H = 1080, 1040
WHITE = (255, 255, 255)
INK = (20, 20, 20)
GREY = (120, 120, 120)
LIGHT = (225, 225, 225)
RED = (230, 30, 40)
YEL = (255, 214, 60)
GOLD = (245, 190, 30)
BLUE = (70, 105, 190)
SKY = (90, 170, 255)
GREEN = (60, 170, 60)
BROWN = (120, 70, 40)
TAN = (222, 170, 100)
SKIN = (250, 196, 170)
PINK = (255, 150, 170)
ORANGE = (245, 130, 40)
PURPLE = (140, 80, 200)
PAPER_DERANGED = (231, 225, 203)   # "look": "deranged": old, slightly sickly paper
SICK = (150, 160, 110)             # muted sickly green for the deranged look

FONT_DIR = Path(__file__).resolve().parent / "fonts"
HAND = "PatrickHand-Regular"      # everyday handwriting
BRUSH = "CaveatBrush-Regular"     # loud red marker for big words

BOIL = 0          # set by the engine each frame: lines re-wobble 10 times a second
rng = np.random.default_rng(1)

# ------------------------------------------------------------------ basics
_fonts = {}
def F(size, face=HAND):
    k = (max(6, int(size)), face)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(str(FONT_DIR / (face + ".ttf")), k[0])
    return _fonts[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in_out(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):
    """0..1 with a little overshoot: makes things pop in."""
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k

def noise(key, i):
    h = (hash((key, i, BOIL)) & 0xFFFF) / 0xFFFF
    return h * 2 - 1

# ------------------------------------------------------------------ wobbly primitives
def _wobble(pts, amp, key, closed):
    out, c = [], 0
    seq = list(pts) + [pts[0]] if closed else list(pts)
    for (x0, y0), (x1, y1) in zip(seq, seq[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L / 28))
        nx, ny = -(y1 - y0) / (L + 1e-6), (x1 - x0) / (L + 1e-6)
        for i in range(n):
            u = i / n; o = noise(key, c) * amp; c += 1
            out.append((x0 + (x1 - x0) * u + nx * o, y0 + (y1 - y0) * u + ny * o))
    if not closed:
        out.append(seq[-1])
    return out

def wline(d, pts, w=9, col=INK, amp=3.5, key="l", closed=False):
    """A hand-drawn line through pts (list of (x, y)). key: any unique name, keeps the wobble stable."""
    p = _wobble(pts, amp, key, closed)
    if closed:
        p = p + [p[0]]
    d.line(p, fill=col, width=int(w), joint="curve")
    r = w / 2
    for q in (p[0], p[-1]):
        d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=col)

def blob_pts(cx, cy, rx, ry, key, n=26, j=0.05):
    return [(cx + rx * math.cos(2 * math.pi * i / n) * (1 + j * noise(key, i)),
             cy + ry * math.sin(2 * math.pi * i / n) * (1 + j * noise(key, i))) for i in range(n)]

def wblob(d, cx, cy, rx, ry, fill=None, w=8, key="b", off=(7, 5), col=INK):
    """Wobbly ellipse. fill is offset a little from the outline, like a sloppy paint fill."""
    pts = blob_pts(cx, cy, rx, ry, key)
    if fill:
        d.polygon([(x + off[0], y + off[1]) for x, y in pts], fill=fill)
    if w:
        d.line(pts + [pts[0]], fill=col, width=int(w), joint="curve")

def wrect(d, x0, y0, x1, y1, fill=None, w=8, key="r", off=(8, 6), col=INK):
    if fill:
        d.polygon([(x0 + off[0], y0 + off[1]), (x1 + off[0], y0 + off[1]), (x1 + off[0], y1 + off[1]),
                   (x0 + off[0], y1 + off[1])], fill=fill)
    if w:
        wline(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], w=w, key=key, closed=True, col=col)

def wpoly(d, pts, fill=None, w=8, key="p", off=(6, 4), col=INK):
    if fill:
        d.polygon([(x + off[0], y + off[1]) for x, y in pts], fill=fill)
    if w:
        wline(d, pts, w=w, key=key, closed=True, col=col)

def text(d, x, y, s, size, col=INK, face=HAND, anchor="mm"):
    """Handwritten text centred on (x, y). Keep body text 60+ and titles 90+ for phones."""
    if size >= 6:
        d.text((x, y), s, font=F(size, face), fill=col, anchor=anchor)

def fit(s, max_w, size, face=HAND):
    """Largest size <= size at which s fits in max_w pixels."""
    while size > 12 and F(size, face).getlength(s) > max_w:
        size -= 2
    return size

def arrow(d, x0, y0, x1, y1, w=8, col=RED, key="arr", head=34):
    wline(d, [(x0, y0), (x1, y1)], w=w, col=col, key=key)
    a = math.atan2(y1 - y0, x1 - x0)
    for s in (-1, 1):
        wline(d, [(x1, y1), (x1 - head * math.cos(a + s * 0.5), y1 - head * math.sin(a + s * 0.5))], w=w, col=col, key=key + str(s))

def bubble(d, x, y, s, size=60, tail="left", key="bub"):
    """Speech bubble centred on (x, y) with s inside."""
    tw = F(size).getlength(s)
    wblob(d, x, y, tw / 2 + 50, size * 0.9, fill=WHITE, w=6, key=key, off=(0, 0))
    tx = x - tw / 4 if tail == "left" else x + tw / 4
    wline(d, [(tx, y + size * 0.85), (tx - 20 if tail == "left" else tx + 20, y + size * 1.5)], w=6, key=key + "t")
    text(d, x, y, s, size)

def starburst(d, cx, cy, r, k=1.0, key="boom", col=YEL, col2=(255, 244, 170)):
    if k < 0.03:
        return
    n, pts = 18, []
    for i in range(n * 2):
        a = math.pi * i / n
        rr = r * k * (1.0 if i % 2 == 0 else 0.55) * (1 + 0.08 * noise(key, i))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=col)
    d.polygon([(cx + (x - cx) * 0.62, cy + (y - cy) * 0.62) for x, y in pts], fill=col2)
    wline(d, pts, w=8, key=key + "o", closed=True)

def speedlines(d, cx, cy, r0, r1, n=40, key="speed", w=5, col=INK):
    for i in range(n):
        a = 2 * math.pi * i / n + noise(key, i) * 0.12
        ra = r0 * (1 + 0.15 * noise(key, i + 50))
        d.line([(cx + ra * math.cos(a), cy + ra * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], fill=col, width=w)

def sparkle(d, x, y, r, key="spk"):
    pts = [(x + (r if i % 2 == 0 else r * 0.28) * math.cos(math.pi * i / 4),
            y + (r if i % 2 == 0 else r * 0.28) * math.sin(math.pi * i / 4)) for i in range(8)]
    d.polygon(pts, fill=YEL)
    wline(d, pts, w=4, key=key, closed=True, amp=1.5)

def flag(d, x, y, t, key="flag", h=150, col=RED):
    wline(d, [(x, y), (x, y - h)], w=7, key=key + "p")
    wv = 10 * math.sin(t * 9)
    pts = [(x, y - h), (x + 90, y - h + 20 + wv), (x, y - h + 55)]
    d.polygon([(px + 4, py + 3) for px, py in pts], fill=col)
    wline(d, pts, w=5, key=key + "f", closed=True)

def rays(d, cx, cy, t, n=12, r0=330, r1=900, col=YEL, key="ray"):
    for i in range(n):
        a = math.radians(i * 360 / n + t * 10)
        wline(d, [(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], w=10, col=col, key=f"{key}{i}")

def crown(d, cx, cy, k=1.0, key="crown"):
    pts = [(-80, 0), (-90, -90), (-40, -40), (0, -110), (40, -40), (90, -90), (80, 0)]
    pp = [(cx + x * k, cy + y * k) for x, y in pts]
    wpoly(d, pp, fill=GOLD, key=key)

def dust(d, cx, cy, g, key="dust"):
    """A puff of dust; g goes 0..1 over about half a second."""
    for i, dx in enumerate((-260, -170, 170, 260)):
        wblob(d, cx + dx * (0.6 + 0.6 * g), cy - 30 * g, 50 + 40 * g, 38 + 30 * g, fill=LIGHT, w=6, key=f"{key}{i}", off=(0, 0))

# ------------------------------------------------------------------ sprites (critters)
def make_sprite(draw_fn, size, variants=3):
    """Turn a doodle drawing into a rotatable sprite set (36 angles x boil variants).
    draw_fn(d, cx, cy, L, var) draws the critter FACING RIGHT, about L pixels long, centred on (cx, cy)."""
    sets = []
    for v in range(variants):
        s = 3
        L = size * s
        big = Image.new("RGBA", (int(L * 1.7), int(L * 1.7)), (0, 0, 0, 0))
        draw_fn(ImageDraw.Draw(big), big.width / 2, big.height / 2, L, v)
        frames = []
        for a in range(0, 360, 10):
            r = big.rotate(a, resample=Image.BICUBIC)
            frames.append(r.resize((r.width // s, r.height // s), Image.LANCZOS))
        sets.append(frames)
    return sets

def put(img, sprite_set, x, y, vx=1.0, vy=0.0):
    """Paste a sprite at (x, y) facing along (vx, vy)."""
    ang = math.degrees(math.atan2(-vy, vx)) % 360
    sp = sprite_set[BOIL % len(sprite_set)][int(round(ang / 10)) % 36]
    img.paste(sp, (int(x - sp.width / 2), int(y - sp.height / 2)), sp)

def draw_ant(d, cx, cy, L, var, col=INK):
    r = np.random.default_rng(100 + var)
    j = lambda a: a * (1 + r.uniform(-0.12, 0.12))
    x0, lw = cx - L / 2, max(2, int(L * 0.06))
    for fx in (0.4, 0.52, 0.64):
        for sg in (-1, 1):
            px = x0 + L * fx
            d.line([(px, cy), (px + j(L * 0.08), cy + sg * j(L * 0.32))], fill=col, width=lw)
    for sg in (-1, 1):
        d.line([(x0 + L * 0.9, cy), (x0 + L * 1.08, cy + sg * j(L * 0.16))], fill=col, width=lw)
    d.ellipse([x0, cy - j(L * 0.17), x0 + j(L * 0.42), cy + L * 0.17], fill=col)
    d.ellipse([x0 + L * 0.4, cy - L * 0.08, x0 + L * 0.64, cy + L * 0.08], fill=col)
    d.ellipse([x0 + L * 0.62, cy - j(L * 0.14), x0 + L * 0.92, cy + L * 0.14], fill=col)

_sprite_cache = {}
def ant_sprites(size=30):
    if size not in _sprite_cache:
        _sprite_cache[size] = make_sprite(draw_ant, size)
    return _sprite_cache[size]

# ------------------------------------------------------------------ crowds of critters
class Wander:
    """n critters wandering around a box (default: whole stage), wrapping at the edges."""
    def __init__(self, n, sprites, box=(0, 0, STAGE_W, STAGE_H), speed=(2, 4.5), seed=0):
        g = np.random.default_rng(seed)
        self.box, self.sprites, self.g = box, sprites, g
        x0, y0, x1, y1 = box
        self.p = np.column_stack([g.uniform(x0, x1, n), g.uniform(y0, y1, n)])
        self.h = g.uniform(0, 2 * np.pi, n)
        self.sp = g.uniform(*speed, n)
    def draw(self, img):
        x0, y0, x1, y1 = self.box
        self.h += self.g.normal(0, 0.18, len(self.h))
        v = np.column_stack([np.cos(self.h), np.sin(self.h)]) * self.sp[:, None]
        self.p += v
        self.p[:, 0] = x0 + (self.p[:, 0] - x0) % (x1 - x0)
        self.p[:, 1] = y0 + (self.p[:, 1] - y0) % (y1 - y0)
        for (x, y), (vx, vy) in zip(self.p, v):
            put(img, self.sprites, x, y, vx, vy)

class March:
    """A column of critters walking in a line (dir +1 right, -1 left)."""
    def __init__(self, n, sprites, x, y, gap=46, speed=6, direction=-1):
        self.x = x + np.arange(n) * gap * (-direction)
        self.y, self.sp, self.dir, self.sprites = y, speed, direction, sprites
    def draw(self, img, t, extra=None):
        self.x += self.sp * self.dir
        for i, x in enumerate(self.x):
            yy = self.y + 6 * math.sin(i + t * 9)
            if extra:
                extra(x, yy, i)
            put(img, self.sprites, x, yy, self.dir, 0)
    @property
    def leader(self):
        return self.x[0]

class Swarm:
    """A real swarm simulation: n critters pour in from the stage edges and pile onto targets.
    targets: array of (x, y) points (StickPerson.targets(n) gives points on a body).
    Each dot can stand for many critters: use .arrived_count() * per_dot in a counter."""
    def __init__(self, sprites, targets, start=0.3, end=4.0, speed=(5, 10), seed=0, edges="all"):
        g = np.random.default_rng(seed)
        n = len(targets)
        side = g.integers(0, 4, n) if edges == "all" else np.full(n, {"left": 0, "right": 1, "top": 2, "bottom": 3}[edges])
        x = np.where(side == 0, -30, np.where(side == 1, STAGE_W + 30, g.uniform(0, STAGE_W, n)))
        y = np.where(side == 2, -30, np.where(side == 3, STAGE_H + 30, g.uniform(0, STAGE_H, n)))
        self.p = np.column_stack([x, y]).astype(float)
        self.tg = np.asarray(targets, float)
        self.delay = g.uniform(start, end, n)
        self.sp = g.uniform(*speed, n)
        self.v = np.tile([1.0, 0.0], (n, 1))
        self.g, self.sprites, self.arr = g, sprites, np.zeros(n, bool)
    def draw(self, img, t):
        act = t > self.delay
        vec = self.tg - self.p
        dist = np.linalg.norm(vec, axis=1) + 1e-6
        self.arr = dist < 8
        v = vec / dist[:, None] * self.sp[:, None] + self.g.normal(0, 1.6, vec.shape)
        v[self.arr] = self.g.normal(0, 1.2, (int(self.arr.sum()), 2))
        v[~act] = 0
        self.p += v
        moving = act & (np.abs(v).sum(1) > 0.1)
        self.v[moving] = v[moving]
        for (x, y), (vx, vy), a in zip(self.p, self.v, act):
            if a:
                put(img, self.sprites, x, y, vx, vy)
    def arrived_frac(self):
        return float(self.arr.mean())
    def arrived_count(self):
        return int(self.arr.sum())

# ------------------------------------------------------------------ characters
class StickPerson:
    """A doodle stick person (Kevin is the channel's recurring everyman).
    draw(d, mood) moods: calm, happy, worried, panic, dead, smug, stare, grin. arms: down, up, wave, point.
    stare: huge round eyes with pin-prick pupils, tiny mouth (the deranged look). grin: dot eyes, far too wide a smile."""
    def __init__(self, x, y, scale=1.0, name="kevin"):
        self.x, self.y, self.k, self.name = x, y, scale, name   # (x, y) = centre of the head
    def segs(self, arms="down", t=0.0):
        x, y, k = self.x, self.y, self.k
        neck, hip = (x, y + 80 * k), (x + 5 * k, y + 300 * k)
        sh = (x + 2 * k, y + 140 * k)
        if arms == "up":
            la = (x - 110 * k, y - 40 * k + 12 * math.sin(t * 25)); ra = (x + 115 * k, y - 40 * k + 12 * math.sin(t * 25 + 1))
        elif arms == "wave":
            la = (x - 120 * k, y + 220 * k); ra = (x + 130 * k, y + 20 * k + 30 * math.sin(t * 10) * k)
        elif arms == "point":
            la = (x - 120 * k, y + 220 * k); ra = (x + 190 * k, y + 120 * k)
        else:
            la = (x - 120 * k, y + 220 * k); ra = (x + 125 * k, y + 220 * k)
        return [(neck, hip), (sh, la), (sh, ra), (hip, (x - 75 * k, y + 470 * k)), (hip, (x + 85 * k, y + 470 * k))]
    def feet_y(self):
        return self.y + 470 * self.k
    def draw(self, d, mood="calm", arms="down", t=0.0, label=True):
        x, y, k = self.x, self.y, self.k
        for i, (a, b) in enumerate(self.segs(arms, t)):
            wline(d, [a, b], w=max(5, 12 * k), key=f"{self.name}seg{i}")
        wblob(d, x, y, 82 * k, 76 * k, fill=WHITE, w=max(5, 10 * k), key=self.name + "head", off=(0, 0))
        e1, e2 = (x - 28 * k, y - 14 * k), (x + 26 * k, y - 18 * k)
        if mood in ("panic", "worried"):
            r = 24 * k if mood == "panic" else 14 * k
            for i, (ex, ey) in enumerate((e1, e2)):
                wblob(d, ex, ey, r, r, w=max(3, 6 * k), key=f"{self.name}e{i}")
                d.ellipse([ex - 3 * k, ey - 3 * k, ex + 3 * k, ey + 3 * k], fill=INK)
        elif mood == "stare":
            for i, (ex, ey) in enumerate((e1, e2)):
                wblob(d, ex, ey, 27 * k, 27 * k, fill=WHITE, w=max(3, 6 * k), key=f"{self.name}st{i}", off=(0, 0))
                d.ellipse([ex - 4 * k, ey - 4 * k, ex + 4 * k, ey + 4 * k], fill=INK)
        elif mood == "dead":
            for i, (ex, ey) in enumerate((e1, e2)):
                wline(d, [(ex - 12 * k, ey - 12 * k), (ex + 12 * k, ey + 12 * k)], w=6 * k, key=f"{self.name}x{i}a")
                wline(d, [(ex - 12 * k, ey + 12 * k), (ex + 12 * k, ey - 12 * k)], w=6 * k, key=f"{self.name}x{i}b")
        else:
            for i, (ex, ey) in enumerate((e1, e2)):
                wblob(d, ex, ey, 7 * k, 7 * k, fill=INK, w=4, key=f"{self.name}d{i}")
        if mood == "panic":
            wblob(d, x, y + 38 * k, 16 * k, 20 * k, fill=INK, w=5, key=self.name + "mo", off=(0, 0))
            wblob(d, x + 96 * k, y - 40 * k + (t * 120) % 60, 8 * k, 13 * k, fill=SKY, w=4, key=self.name + "sw")
        elif mood == "stare":
            wline(d, [(x - 9 * k, y + 40 * k), (x + 9 * k, y + 41 * k)], w=5 * k, key=self.name + "stm")
        elif mood == "grin":
            d.arc([x - 58 * k, y - 4 * k, x + 58 * k, y + 52 * k], 15, 165, fill=INK, width=int(7 * k))
            for j in range(-3, 4):
                xx = x + j * 14 * k
                wline(d, [(xx, y + 34 * k), (xx, y + 46 * k)], w=3 * k, key=f"{self.name}gt{j}")
        elif mood == "happy":
            d.arc([x - 32 * k, y + 0 * k, x + 32 * k, y + 44 * k], 20, 160, fill=INK, width=int(7 * k))
        elif mood == "smug":
            wline(d, [(x - 30 * k, y + 30 * k), (x + 10 * k, y + 34 * k), (x + 32 * k, y + 22 * k)], w=7 * k, key=self.name + "sm")
        elif mood == "worried":
            wline(d, [(x - 26 * k, y + 36 * k), (x - 8 * k, y + 28 * k), (x + 10 * k, y + 36 * k), (x + 28 * k, y + 28 * k)], w=6 * k, key=self.name + "wm")
        else:
            wline(d, [(x - 30 * k, y + 26 * k), (x + 26 * k, y + 30 * k)], w=7 * k, key=self.name + "m")
    def targets(self, n, seed=0, arms="down"):
        """n points spread over the body, for a Swarm to pile onto."""
        g = np.random.default_rng(seed)
        segs = self.segs(arms)
        out = []
        for _ in range(n):
            if g.random() < 0.25:
                a = g.uniform(0, 2 * np.pi); r = 80 * self.k * math.sqrt(g.random())
                out.append((self.x + r * math.cos(a), self.y + r * math.sin(a)))
            else:
                (x0, y0), (x1, y1) = segs[g.integers(0, len(segs))]
                u = g.random()
                out.append((x0 + (x1 - x0) * u + g.normal(0, 14), y0 + (y1 - y0) * u + g.normal(0, 14)))
        return np.array(out)
    def name_tag(self, d, dx=290, dy=-120, col=RED):
        text(d, self.x + dx, self.y + dy, self.name, 70, col)
        arrow(d, self.x + dx - 40, self.y + dy + 30, self.x + 100 * self.k, self.y - 10 * self.k, w=7, col=col, key=self.name + "tag", head=30)
