"""wk001: What if every ant on Earth declared war on humans? The full simulation (weekly long video).

Same stage as the Shorts (1080 x 1040); the engine draws the side panel (title, chapter, board, captions).
Art helpers (big_ant, jeans, sandwich, suitcases) come from ep001's scenes.py, extended.
Every scene only cues its own words and keeps its own state.
"""
from engine.kit import *
from PIL import Image, ImageDraw

ANT = ant_sprites(30)
ANT_S = ant_sprites(17)
ANT_B = ant_sprites(56)


def _tint(col, size):
    return make_sprite(lambda d, cx, cy, L, v: draw_ant(d, cx, cy, L, v, col=col), size)


ANT_RED = _tint((160, 40, 30), 30)
ANT_ORG = _tint((205, 110, 30), 30)
ANT_GRY = _tint((105, 105, 115), 30)
ANT_SIL = _tint((150, 155, 175), 64)
KINDS = [ANT, ANT_RED, ANT_ORG, ANT_GRY]
KINDS_B = [ANT_B, _tint((160, 40, 30), 50), _tint((205, 110, 30), 50), _tint((105, 105, 115), 50)]


def _caterpillar(d, cx, cy, L, var):
    r, lw = L * 0.12, max(2, int(L * 0.03))
    for i in range(5):
        x = cx - L * 0.42 + i * L * 0.19
        y = cy + (r * 0.4 if (i + var) % 2 else -r * 0.4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=GREEN, outline=INK, width=lw)
    hx = cx + L * 0.45
    d.ellipse([hx - r * 1.15, cy - r * 1.15, hx + r * 1.15, cy + r * 1.15], fill=(120, 210, 110), outline=INK, width=lw)
    d.ellipse([hx, cy - r * 0.6, hx + r * 0.5, cy - r * 0.1], fill=INK)


def _beetle(d, cx, cy, L, var):
    lw = max(2, int(L * 0.05))
    for fx in (-0.15, 0.05, 0.22):
        for sg in (-1, 1):
            d.line([(cx + fx * L, cy), (cx + fx * L + L * 0.1, cy + sg * L * 0.38)], fill=INK, width=lw)
    d.ellipse([cx - L * 0.42, cy - L * 0.28, cx + L * 0.26, cy + L * 0.28], fill=(90, 60, 170), outline=INK, width=lw)
    d.line([(cx - L * 0.42, cy), (cx + L * 0.24, cy)], fill=INK, width=lw)
    d.ellipse([cx + L * 0.2, cy - L * 0.15, cx + L * 0.48, cy + L * 0.15], fill=INK)


def _termite(d, cx, cy, L, var):
    lw = max(2, int(L * 0.04))
    for fx in (0.0, 0.12, 0.24):
        for sg in (-1, 1):
            d.line([(cx + fx * L - L * 0.1, cy), (cx + fx * L, cy + sg * L * 0.3)], fill=INK, width=lw)
    d.ellipse([cx - L * 0.48, cy - L * 0.16, cx + L * 0.05, cy + L * 0.16], fill=(240, 225, 190), outline=INK, width=lw)
    d.ellipse([cx + L * 0.05, cy - L * 0.12, cx + L * 0.4, cy + L * 0.12], fill=(200, 120, 50), outline=INK, width=lw)


def _shovel(d, cx, cy, L, var):
    lw = max(3, int(L * 0.06))
    d.line([(cx - L * 0.15, cy), (cx + L * 0.45, cy)], fill=(150, 95, 50), width=lw * 2)
    d.line([(cx + L * 0.45, cy - L * 0.1), (cx + L * 0.45, cy + L * 0.1)], fill=INK, width=lw)
    d.polygon([(cx - L * 0.15, cy - L * 0.16), (cx - L * 0.5, cy - L * 0.12), (cx - L * 0.58, cy),
               (cx - L * 0.5, cy + L * 0.12), (cx - L * 0.15, cy + L * 0.16)], fill=(170, 170, 180), outline=INK)


CAT = make_sprite(_caterpillar, 46)
BEETLE = make_sprite(_beetle, 40)
TERMITE = make_sprite(_termite, 36)
SHOVEL = make_sprite(_shovel, 84)


# ------------------------------------------------------------------ small helpers
def q(c, w, nth=0):
    """Cue a word of THIS line; never crashes (falls back to mid-scene)."""
    try:
        return c.cue(w, nth)
    except KeyError:
        return c.T * 0.5


def boom_t(c, x, y, r=200, at=0.0, dur=0.9):
    """boom that clears away after dur seconds."""
    if c.t < at + dur:
        boom(c, x, y, r, at=at)


def st(c, s, x, y, size=90, at=0.0, ang=-6, sfx="thud"):
    """A stamp that always fits the stage."""
    fs = fit(s, 820, size, BRUSH)
    y = min(y, 1040 - 1.75 * fs)   # keep the whole stamp (and its outline) on the stage
    stamp(c, s, x, y, fs, at=at, ang=ang, sfx=sfx)


def layer(c, fn, ky=1.0, flip_x=False):
    """Draw fn(d) on a transparent sheet, squash/flip it vertically by ky (-1..1) around the middle, paste it."""
    tmp = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
    fn(ImageDraw.Draw(tmp))
    if ky < 0:
        tmp = tmp.transpose(Image.FLIP_TOP_BOTTOM)
    if flip_x:
        tmp = tmp.transpose(Image.FLIP_LEFT_RIGHT)
    h = max(2, int(STAGE_H * abs(ky)))
    if h != STAGE_H:
        tmp = tmp.resize((STAGE_W, h))
    c.img.paste(tmp, (0, (STAGE_H - h) // 2), tmp)


def Mar(n, sprites, x, y, **kw):
    """engine March, but always with float positions."""
    return March(n, sprites, float(x), float(y), **kw)


class Route:
    """A polyline you can walk along: at(u) gives (x, y, dx, dy) for u in 0..1."""
    def __init__(self, pts):
        self.p = np.array(pts, float)
        seg = np.diff(self.p, axis=0)
        self.L = np.hypot(seg[:, 0], seg[:, 1])
        self.c = np.concatenate([[0], np.cumsum(self.L)])

    def at(self, u):
        s = clamp(u) * self.c[-1]
        i = min(max(int(np.searchsorted(self.c, s, "right")) - 1, 0), len(self.L) - 1)
        f = (s - self.c[i]) / self.L[i]
        a, b = self.p[i], self.p[i + 1]
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, b[0] - a[0], b[1] - a[1]

    def upto(self, u0, u1, n=50):
        return [self.at(u0 + (u1 - u0) * i / n)[:2] for i in range(n + 1)]


class Pocket:
    """Critters milling inside a circle that can move around (drawn relative to its centre)."""
    def __init__(self, n, r, seed=0):
        g = np.random.default_rng(seed)
        a, rr = g.uniform(0, 2 * np.pi, n), r * np.sqrt(g.uniform(0, 1, n))
        self.p = np.column_stack([rr * np.cos(a), rr * np.sin(a)])
        self.h, self.r, self.g = g.uniform(0, 2 * np.pi, n), r, g

    def draw(self, img, cx, cy, sprites, sp=2.6):
        self.h += self.g.normal(0, 0.25, len(self.h))
        v = np.column_stack([np.cos(self.h), np.sin(self.h)]) * sp
        self.p += v
        out = np.hypot(self.p[:, 0], self.p[:, 1]) > self.r
        self.h[out] += np.pi
        self.p[out] *= 0.96
        for (x, y), (vx, vy) in zip(self.p, v):
            put(img, sprites, cx + x, cy + y, vx, vy)


def suitcases(d):
    def f(x, y, i):
        d.rectangle([x - 16, y - 34, x + 8, y - 14], fill=(150, 95, 50), outline=INK, width=3)
        d.line([(x - 8, y - 38), (x, y - 38)], fill=INK, width=3)
    return f


def head(d, x, y, k, mood="calm", key="h", t=0.0, beard=False):
    """Kevin's head (same face as StickPerson) for custom poses."""
    if beard:   # a bushy grey beard under the chin, wider than tall, so it reads as a beard
        wblob(d, x, y + 78 * k, 70 * k, 52 * k, fill=(205, 205, 205), w=max(3, 6 * k), key=key + "bd", off=(0, 0))
        for i, sx in enumerate((-40, -14, 12, 38)):
            wline(d, [(x + sx * k, y + 70 * k), (x + sx * 0.9 * k, y + 112 * k)], w=max(2, 4 * k), col=(130, 130, 130), key=f"{key}bs{i}")
    wblob(d, x, y, 82 * k, 76 * k, fill=WHITE, w=max(5, 10 * k), key=key + "hd", off=(0, 0))
    e1, e2 = (x - 28 * k, y - 14 * k), (x + 26 * k, y - 18 * k)
    if mood in ("panic", "worried"):
        r = 24 * k if mood == "panic" else 14 * k
        for i, (ex, ey) in enumerate((e1, e2)):
            wblob(d, ex, ey, r, r, w=max(3, 6 * k), key=f"{key}e{i}")
            d.ellipse([ex - 4 * k, ey - 4 * k, ex + 4 * k, ey + 4 * k], fill=INK)
    else:
        for i, (ex, ey) in enumerate((e1, e2)):
            wblob(d, ex, ey, 7 * k, 7 * k, fill=INK, w=4, key=f"{key}d{i}")
    if mood == "panic":
        wblob(d, x, y + 38 * k, 16 * k, 20 * k, fill=INK, w=5, key=key + "mo", off=(0, 0))
        wblob(d, x + 96 * k, y - 40 * k + (t * 120) % 60, 8 * k, 13 * k, fill=SKY, w=4, key=key + "sw")
    elif mood == "happy":
        d.arc([x - 32 * k, y, x + 32 * k, y + 44 * k], 20, 160, fill=INK, width=int(7 * k))
    elif mood == "smug":
        wline(d, [(x - 30 * k, y + 30 * k), (x + 10 * k, y + 34 * k), (x + 32 * k, y + 22 * k)], w=7 * k, key=key + "sm")
    elif mood == "worried":
        wline(d, [(x - 26 * k, y + 36 * k), (x - 8 * k, y + 28 * k), (x + 10 * k, y + 36 * k), (x + 28 * k, y + 28 * k)], w=6 * k, key=key + "wm")
    else:
        wline(d, [(x - 30 * k, y + 26 * k), (x + 26 * k, y + 30 * k)], w=7 * k, key=key + "m")


def sitter(d, x, y, k, mood="smug", key="sit", t=0.0, arms="hips", beard=False):
    """Kevin sitting: (x, y) is his hip on the seat, legs forward to the right."""
    w = max(5, 12 * k)
    wline(d, [(x, y), (x, y - 220 * k)], w=w, key=key + "b")
    wline(d, [(x, y), (x + 150 * k, y - 6 * k), (x + 175 * k, y + 140 * k)], w=w, key=key + "l1")
    wline(d, [(x, y), (x + 130 * k, y + 8 * k), (x + 140 * k, y + 150 * k)], w=w, key=key + "l2")
    sh = (x, y - 170 * k)
    if arms == "hips":
        for sg in (-1, 1):
            wline(d, [sh, (x + sg * 85 * k, y - 110 * k), (x + sg * 12 * k, y - 50 * k)], w=w, key=f"{key}a{sg}")
    elif arms == "lap":
        for sg in (-1, 1):
            wline(d, [sh, (x + 70 * k, y - 80 * k + sg * 10), (x + 170 * k, y - 60 * k + sg * 12)], w=w, key=f"{key}a{sg}")
    else:   # up
        for sg in (-1, 1):
            wline(d, [sh, (x + sg * 110 * k, y - 330 * k + 10 * math.sin(t * 20 + sg))], w=w, key=f"{key}a{sg}")
    head(d, x, y - 310 * k, k, mood, key + "h", t, beard)


def runner(d, x, y, k, t, key="run"):
    """Kevin running to the right, panicking. (x, y) = centre of the head."""
    w = max(5, 12 * k)
    ph = math.sin(t * 18)
    neck, hip = (x - 10 * k, y + 80 * k), (x - 40 * k, y + 290 * k)
    wline(d, [neck, hip], w=w, key=key + "b")
    for i, s in enumerate((1, -1)):
        knee = (hip[0] + 70 * k * s * ph, hip[1] + 95 * k)
        foot = (hip[0] + 140 * k * s * ph - 20 * k, hip[1] + 180 * k - 25 * k * max(0, s * ph))
        wline(d, [hip, knee, foot], w=w, key=f"{key}l{i}")
        sh = (x - 15 * k, y + 135 * k)
        wline(d, [sh, (sh[0] - 100 * k * s * ph, sh[1] + 60 * k), (sh[0] - 120 * k * s * ph + 30 * k, sh[1] + 10 * k)], w=w, key=f"{key}a{i}")
    head(d, x, y, k, "panic", key + "h", t)


def big_ant(d, cx, cy, k, crown_on=True, key="ba", smirk=True, col=BROWN, sweat=False, t=0.0):
    """The big front-facing ant from ep001 (crown optional)."""
    for sg in (-1, 1):
        for j, (ax, ay) in enumerate(((150, -40), (170, 40), (150, 130))):
            y0 = cy - 120 * k + j * 50 * k
            wline(d, [(cx, y0), (cx + sg * ax * 0.6 * k, y0 + ay * 0.4 * k), (cx + sg * ax * k, y0 + ay * k)], w=max(4, 11 * k), key=f"{key}leg{sg}{j}")
        wline(d, [(cx + sg * 20 * k, cy - 280 * k), (cx + sg * 70 * k, cy - 360 * k), (cx + sg * 110 * k, cy - 350 * k)], w=max(4, 10 * k), key=f"{key}an{sg}")
    wblob(d, cx, cy + 40 * k, 95 * k, 130 * k, fill=col, w=max(4, 10 * k), key=key + "abd")
    wblob(d, cx, cy - 110 * k, 50 * k, 60 * k, fill=col, w=max(4, 10 * k), key=key + "thx")
    wblob(d, cx, cy - 230 * k, 80 * k, 72 * k, fill=col, w=max(4, 10 * k), key=key + "hd")
    for sg in (-1, 1):
        ex, ey = cx + sg * 30 * k, cy - 245 * k
        wblob(d, ex, ey, 22 * k, 22 * k, fill=WHITE, w=max(3, 5 * k), key=f"{key}ey{sg}", off=(0, 0))
        d.ellipse([ex - 8 * k + 6 * k, ey - 2 * k, ex + 8 * k + 6 * k, ey + 14 * k], fill=INK)
    if smirk:
        wline(d, [(cx - 30 * k, cy - 200 * k), (cx, cy - 190 * k), (cx + 30 * k, cy - 202 * k)], w=max(3, 7 * k), key=key + "sm")
    else:
        wblob(d, cx, cy - 192 * k, 14 * k, 10 * k, fill=INK, w=4, key=key + "mo", off=(0, 0))
    if sweat:
        wblob(d, cx + 100 * k, cy - 280 * k + (t * 90) % 50, 10 * k, 16 * k, fill=SKY, w=4, key=key + "swt")
    if crown_on:
        crown(d, cx, cy - 320 * k, k, key=key + "cr")


def jeans(d, cx, cy, sq, k=1.0, key="j"):
    for i, dx in enumerate((-72, 72)):
        wblob(d, cx + dx * k, cy, 82 * k * (1 + sq * 0.15), 92 * k * (1 - sq * 0.15), fill=BLUE, w=max(4, 9 * k), key=f"{key}ch{i}", off=(6, 4))
    wline(d, [(cx, cy - 80 * k), (cx, cy + 40 * k)], w=max(3, 7 * k), key=key + "cr")
    wrect(d, cx - 220 * k, cy - 150 * k, cx + 220 * k, cy - 92 * k, fill=BLUE, w=max(4, 8 * k), key=key + "belt", off=(6, 4))


def sandwich(d, cx, cy, w, key="sw", old=False):
    bread = (170, 160, 90) if old else TAN
    wblob(d, cx, cy + 30, w, 24, fill=bread, key=key + "b1")
    wblob(d, cx, cy + 2, w * 1.05, 13, fill=(250, 220, 60) if not old else (190, 200, 80), key=key + "ch")
    wblob(d, cx, cy - 16, w * 0.95, 13, fill=(230, 50, 45) if not old else (140, 90, 60), key=key + "tom")
    wline(d, [(cx - w * 1.05 + i * w * 2.1 / 10, cy - 34 + (9 if i % 2 else -5)) for i in range(11)], w=11,
          col=GREEN if not old else (110, 130, 60), key=key + "let", amp=2)
    wblob(d, cx, cy - 62, w, 34, fill=bread, key=key + "b2")
    if old:
        for i in range(6):
            wblob(d, cx - w * 0.7 + i * w * 0.28, cy - 70 + (i % 2) * 14, 14, 10, fill=(120, 170, 90), w=3, key=f"{key}m{i}", off=(0, 0))


def globe(d, cx, cy, r, key="gl"):
    wblob(d, cx, cy, r, r, fill=SKY, w=10, key=key, off=(0, 0))
    for i, (dx, dy, rx, ry) in enumerate(((-0.4, -0.35, 0.3, 0.22), (-0.25, 0.25, 0.18, 0.3), (0.3, -0.2, 0.35, 0.25), (0.35, 0.35, 0.2, 0.14))):
        wblob(d, cx + dx * r, cy + dy * r, rx * r, ry * r, fill=GREEN, w=6, key=f"{key}c{i}")


def waves(d, y, t, key="wv", x0=-20, x1=1100, amp=12, col=BLUE, sp=2.0):
    pts = [(x, y + amp * math.sin(x / 55 + t * sp)) for x in range(x0, x1 + 1, 20)]
    wline(d, pts, w=6, col=col, key=key, amp=1.5)


def boat(d, cx, cy, k=1.0, key="bt", sail=True):
    if sail:
        wline(d, [(cx, cy), (cx, cy - 230 * k)], w=max(4, 7 * k), key=key + "m")
        wpoly(d, [(cx + 8 * k, cy - 220 * k), (cx + 130 * k, cy - 40 * k), (cx + 8 * k, cy - 40 * k)], fill=WHITE, w=max(3, 6 * k), key=key + "s", off=(0, 0))
    wpoly(d, [(cx - 160 * k, cy), (cx + 160 * k, cy), (cx + 110 * k, cy + 70 * k), (cx - 110 * k, cy + 70 * k)], fill=BROWN, w=max(4, 8 * k), key=key + "h")


def elephant(d, cx, cy, k=1.0, key="el", t=0.0):
    G = (170, 170, 180)
    for i, dx in enumerate((-150, -70, 60, 140)):
        sw = 12 * math.sin(t * 9 + i * 1.6) * k
        wrect(d, cx + dx * k - 30 * k + sw, cy + 60 * k, cx + dx * k + 30 * k + sw, cy + 200 * k, fill=G, w=max(4, 8 * k), key=f"{key}lg{i}")
    wblob(d, cx, cy, 210 * k, 125 * k, fill=G, w=max(4, 9 * k), key=key + "bd")
    wline(d, [(cx - 205 * k, cy - 10 * k), (cx - 250 * k, cy + 40 * k + 10 * math.sin(t * 8) * k)], w=max(3, 6 * k), key=key + "tl")
    hx, hy = cx + 200 * k, cy - 50 * k
    wline(d, [(hx + 60 * k, hy + 20 * k), (hx + 110 * k, hy + 110 * k), (hx + 90 * k + 20 * math.sin(t * 6) * k, hy + 200 * k)], w=max(8, 34 * k), col=INK, key=key + "tr0")
    wline(d, [(hx + 60 * k, hy + 20 * k), (hx + 110 * k, hy + 110 * k), (hx + 90 * k + 20 * math.sin(t * 6) * k, hy + 200 * k)], w=max(6, 22 * k), col=G, key=key + "tr0", amp=0)
    wblob(d, hx, hy, 95 * k, 85 * k, fill=G, w=max(4, 9 * k), key=key + "hd")
    wblob(d, hx - 55 * k, hy + 10 * k, 60 * k, 80 * k, fill=(150, 150, 165), w=max(4, 8 * k), key=key + "ear")
    wblob(d, hx + 35 * k, hy - 20 * k, 9 * k, 11 * k, fill=INK, w=3, key=key + "ey")
    wblob(d, hx + 60 * k, hy - 60 * k, 9 * k, 14 * k, fill=SKY, w=3, key=key + "sw")


def plane(d, x, y, k=1.0, key="pl"):
    wpoly(d, [(x - 20 * k, y - 10 * k), (x - 50 * k, y - 80 * k), (x - 10 * k, y - 80 * k), (x + 40 * k, y - 10 * k)], fill=LIGHT, w=5, key=key + "w")
    wblob(d, x, y, 120 * k, 26 * k, fill=WHITE, w=6, key=key + "b", off=(0, 0))
    wpoly(d, [(x - 110 * k, y - 10 * k), (x - 140 * k, y - 60 * k), (x - 95 * k, y - 14 * k)], fill=RED, w=5, key=key + "t")
    for i in range(4):
        wblob(d, x - 40 * k + i * 30 * k, y - 4 * k, 7 * k, 7 * k, fill=SKY, w=3, key=f"{key}win{i}", off=(0, 0))


def tree(d, x, y, k=1.0, key="tr", fruit=0, fcol=ORANGE):
    wrect(d, x - 35 * k, y - 320 * k, x + 35 * k, y, fill=BROWN, w=8, key=key + "t")
    for i, (dx, dy, rx, ry) in enumerate(((0, -420, 230, 150), (-170, -330, 130, 100), (170, -340, 140, 100))):
        wblob(d, x + dx * k, y + dy * k, rx * k, ry * k, fill=GREEN, w=8, key=f"{key}c{i}")
    g = np.random.default_rng(len(key))
    for i in range(fruit):
        fx, fy = x + g.uniform(-260, 260) * k, y + g.uniform(-500, -300) * k
        wblob(d, fx, fy, 22 * k, 22 * k, fill=fcol, w=5, key=f"{key}f{i}")


def flower(d, x, y, k=1.0, col=PINK, key="fl", sway=0.0, droop=0.0):
    tx, ty = x + sway + droop * 50 * k, y - 120 * k + droop * 60 * k
    wline(d, [(x, y), ((x + tx) / 2 + 6 * k, (y + ty) / 2), (tx, ty)], w=max(3, 6 * k), col=GREEN, key=key + "st")
    for i in range(5):
        a = i * 2 * math.pi / 5
        wblob(d, tx + 26 * k * math.cos(a), ty + 26 * k * math.sin(a), 18 * k, 18 * k, fill=col, w=4, key=f"{key}p{i}", off=(0, 0))
    wblob(d, tx, ty, 14 * k, 14 * k, fill=YEL, w=4, key=key + "c", off=(0, 0))


def dino(d, cx, cy, k=1.0, key="dn", t=0.0, col=GREEN, dazed=False):
    bob = 6 * math.sin(t * 6) * k
    for i, dx in enumerate((-150, -60, 70, 150)):
        sw = 14 * math.sin(t * 6 + i * 1.7) * k
        wrect(d, cx + dx * k - 32 * k + sw, cy + 80 * k, cx + dx * k + 32 * k + sw, cy + 250 * k, fill=col, w=8, key=f"{key}lg{i}")
    for w_, c_ in ((60, INK), (44, col)):
        wline(d, [(cx - 180 * k, cy + 20 * k), (cx - 330 * k, cy + 90 * k), (cx - 430 * k, cy + 110 * k)], w=w_ * k, col=c_, key=key + "tail", amp=0 if c_ == col else 3.5)
        wline(d, [(cx + 150 * k, cy - 20 * k + bob), (cx + 230 * k, cy - 170 * k + bob), (cx + 280 * k, cy - 280 * k + bob)], w=w_ * k, col=c_, key=key + "neck", amp=0 if c_ == col else 3.5)
    wblob(d, cx, cy, 240 * k, 140 * k, fill=col, w=9, key=key + "bd")
    hx, hy = cx + 310 * k, cy - 300 * k + bob
    wblob(d, hx, hy, 65 * k, 42 * k, fill=col, w=8, key=key + "hd")
    if dazed:
        for i in range(2):
            wline(d, [(hx + (8 + i * 24 - 8) * k, hy - 20 * k), (hx + (8 + i * 24 + 8) * k, hy - 4 * k)], w=5, key=f"{key}x{i}a")
            wline(d, [(hx + (8 + i * 24 - 8) * k, hy - 4 * k), (hx + (8 + i * 24 + 8) * k, hy - 20 * k)], w=5, key=f"{key}x{i}b")
    else:
        wblob(d, hx + 20 * k, hy - 12 * k, 8 * k, 8 * k, fill=INK, w=3, key=key + "ey")
        wline(d, [(hx + 15 * k, hy + 15 * k), (hx + 50 * k, hy + 10 * k)], w=5, key=key + "mo")
    for i in range(4):
        wblob(d, cx - 120 * k + i * 80 * k, cy - 70 * k, 22 * k, 16 * k, fill=(40, 130, 40), w=4, key=f"{key}sp{i}", off=(0, 0))


def dial(d, cx, cy, r, frac, key="dl", col=RED):
    pts = [(cx + r * math.cos(math.pi + math.pi * i / 30), cy + r * math.sin(math.pi + math.pi * i / 30)) for i in range(31)]
    wline(d, pts + [(cx + r, cy), (cx - r, cy)], w=9, key=key + "o", closed=False)
    for i in range(9):
        a = math.pi + math.pi * i / 8
        wline(d, [(cx + r * 0.84 * math.cos(a), cy + r * 0.84 * math.sin(a)), (cx + r * math.cos(a), cy + r * math.sin(a))], w=5, key=f"{key}t{i}")
    a = math.pi + math.pi * clamp(frac)
    wline(d, [(cx, cy), (cx + r * 0.85 * math.cos(a), cy + r * 0.85 * math.sin(a))], w=11, col=col, key=key + "n")
    wblob(d, cx, cy, 18, 18, fill=INK, w=4, key=key + "c", off=(0, 0))


def balance(d, cx, cy, tilt, key="bal", L=310):
    """Old-fashioned scale. tilt > 0: left side goes down. Returns the two pan centres."""
    wline(d, [(cx, cy), (cx, cy + 360)], w=12, key=key + "p")
    wrect(d, cx - 130, cy + 360, cx + 130, cy + 400, fill=BROWN, w=7, key=key + "base")
    lx, ly = cx - L * math.cos(tilt), cy + L * math.sin(tilt)
    rx, ry = cx + L * math.cos(tilt), cy - L * math.sin(tilt)
    wline(d, [(lx, ly), (rx, ry)], w=12, key=key + "beam")
    wblob(d, cx, cy, 20, 20, fill=GOLD, w=5, key=key + "pv", off=(0, 0))
    pans = []
    for i, (px, py) in enumerate(((lx, ly), (rx, ry))):
        by = py + 170
        wline(d, [(px - 110, by), (px, py), (px + 110, by)], w=4, key=f"{key}s{i}")
        wpoly(d, [(px - 130, by), (px + 130, by), (px + 90, by + 40), (px - 90, by + 40)], fill=GOLD, w=6, key=f"{key}pan{i}")
        pans.append((px, by))
    return pans


def snail(d, x, y, k=1.0, key="sn", t=0.0):
    wblob(d, x + 10 * k, y, 90 * k, 22 * k, fill=(230, 200, 150), w=6, key=key + "f")
    wblob(d, x, y - 55 * k, 62 * k, 58 * k, fill=(200, 140, 70), w=7, key=key + "sh")
    pts = [(x + 34 * k * (1 - i / 24) * math.cos(i * 0.5), y - 55 * k + 34 * k * (1 - i / 24) * math.sin(i * 0.5)) for i in range(24)]
    wline(d, pts, w=5, key=key + "sp", amp=1)
    for s in (0, 1):
        wline(d, [(x + 80 * k, y - 10 * k), (x + 95 * k + s * 18 * k, y - 70 * k)], w=4, key=f"{key}e{s}")
        wblob(d, x + 95 * k + s * 18 * k, y - 76 * k, 8 * k, 8 * k, fill=WHITE, w=3, key=f"{key}eb{s}", off=(0, 0))
    wblob(d, x + 130 * k, y - 80 * k + (t * 80) % 40, 7 * k, 11 * k, fill=SKY, w=3, key=key + "sw")


def heart(d, x, y, r, key="hrt", col=RED):
    pts = [(x + r * 16 * math.sin(a) ** 3 / 16, y - r * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16)
           for a in np.linspace(0, 2 * math.pi, 28)]
    wpoly(d, pts, fill=col, w=5, key=key, off=(0, 0))


def trophy(d, cx, cy, k=1.0, key="tro", ang=0.0):
    pts = [(-90, -110), (90, -110), (60, 10), (15, 40), (15, 90), (60, 110), (-60, 110), (-15, 90), (-15, 40), (-60, 10)]
    ca, sa = math.cos(ang), math.sin(ang)
    P = [(cx + (x * ca - y * sa) * k, cy + (x * sa + y * ca) * k) for x, y in pts]
    for sg in (-1, 1):
        hx, hy = sg * 100, -60
        wblob(d, cx + (hx * ca - hy * sa) * k, cy + (hx * sa + hy * ca) * k, 35 * k, 40 * k, w=max(4, 8 * k), key=f"{key}hd{sg}")
    wpoly(d, P, fill=GOLD, w=max(4, 8 * k), key=key)


def car(d, x, y, k=1.0, col=RED, key="car"):
    wrect(d, x - 120 * k, y - 50 * k, x + 120 * k, y + 20 * k, fill=col, w=7, key=key + "b")
    wpoly(d, [(x - 70 * k, y - 50 * k), (x - 40 * k, y - 100 * k), (x + 50 * k, y - 100 * k), (x + 80 * k, y - 50 * k)], fill=SKY, w=6, key=key + "r")
    for i, dx in enumerate((-70, 70)):
        wblob(d, x + dx * k, y + 25 * k, 28 * k, 28 * k, fill=INK, w=5, key=f"{key}w{i}", off=(0, 0))


def penguin(d, x, y, k=1.0, key="pg", t=0.0):
    sw = 4 * math.sin(t * 7)
    wblob(d, x + sw, y, 45 * k, 70 * k, fill=INK, w=5, key=key + "b", off=(0, 0))
    wblob(d, x + sw, y + 8 * k, 30 * k, 52 * k, fill=WHITE, w=0, key=key + "w", off=(0, 0))
    wblob(d, x + sw, y - 70 * k, 32 * k, 30 * k, fill=INK, w=5, key=key + "h", off=(0, 0))
    wblob(d, x + sw + 10 * k, y - 75 * k, 8 * k, 8 * k, fill=WHITE, w=2, key=key + "e", off=(0, 0))
    wpoly(d, [(x + sw + 25 * k, y - 70 * k), (x + sw + 50 * k, y - 62 * k), (x + sw + 25 * k, y - 56 * k)], fill=ORANGE, w=3, key=key + "bk", off=(0, 0))


def scoreboard(d, left, right, ls, rs, key="sb", y0=120, y1=560):
    wrect(d, 110, y0, 970, y1, fill=(50, 95, 60), w=10, key=key, off=(0, 0))
    text(d, 320, y0 + 80, left, 80, WHITE, BRUSH)
    text(d, 760, y0 + 80, right, 80, WHITE, BRUSH)
    wline(d, [(540, y0 + 40), (540, y1 - 40)], w=6, col=WHITE, key=key + "m")
    text(d, 320, (y0 + y1) / 2 + 60, ls, 200, YEL, BRUSH)
    text(d, 760, (y0 + y1) / 2 + 60, rs, 200, YEL, BRUSH)


# ------------------------------------------------------------------ intro
def kneeler(d, x, y, k, key, bow=0.0, sign=None, part="all"):
    """A human on their knees, facing right, begging. (x, y) = knee on the ground."""
    w = max(5, 11 * k)
    knee, foot, hip = (x, y), (x - 95 * k, y), (x - 25 * k, y - 120 * k)
    neck = (hip[0] + (55 + 70 * bow) * k, hip[1] - (175 - 60 * bow) * k)
    hx, hy = neck[0] + 35 * k, neck[1] - 60 * k
    hand = (neck[0] + 105 * k, neck[1] - (110 - 50 * bow) * k)
    if part == "sign":
        if sign:
            tw = F(46).getlength(sign) / 2 + 22
            up = 70 * k if key[-1] in "13579" else 0
            wline(d, [hand, (hand[0], hand[1] - 30 * k - up)], w=6, key=key + "sgp")
            wrect(d, hand[0] - tw, hand[1] - 120 * k - up, hand[0] + tw, hand[1] - 30 * k - up, fill=WHITE, w=6, key=key + "sg", off=(0, 0))
            text(d, hand[0], hand[1] - 75 * k - up, sign, 46)
        return
    wline(d, [foot, knee, hip, neck], w=w, key=key + "b")
    wline(d, [(neck[0] + 5 * k, neck[1] + 25 * k), (hand[0] - 10 * k, hand[1] + 30 * k), hand], w=w, key=key + "a")
    if sign and part == "all":
        tw = F(46).getlength(sign) / 2 + 22
        wrect(d, hand[0] - tw, hand[1] - 120 * k, hand[0] + tw, hand[1] - 30 * k, fill=WHITE, w=6, key=key + "sg", off=(0, 0))
        wline(d, [hand, (hand[0], hand[1] - 30 * k)], w=6, key=key + "sgp")
        text(d, hand[0], hand[1] - 75 * k, sign, 46)
    wblob(d, hx, hy, 56 * k, 52 * k, fill=WHITE, w=max(4, 8 * k), key=key + "hd", off=(0, 0))
    for i, ex in enumerate((-14, 18)):
        wblob(d, hx + ex * k, hy - 8 * k, 10 * k, 10 * k, w=4, key=f"{key}e{i}")
        d.ellipse([hx + ex * k - 3, hy - 8 * k - 3, hx + ex * k + 3, hy - 8 * k + 3], fill=INK)
    wline(d, [(hx - 12 * k, hy + 26 * k), (hx + 4 * k, hy + 20 * k), (hx + 20 * k, hy + 26 * k)], w=5, key=key + "m")
    wblob(d, hx + 18 * k, hy + 10 * k, 5 * k, 9 * k, fill=SKY, w=2, key=key + "tear", off=(0, 0))


def _beg(c, crowd):
    s = c.state
    rays(c.d, 790, 560, c.t, r0=260, r1=820)
    big_ant(c.d, 800, 700, 0.8, key="cba")
    wline(c.d, [(40, 905), (1040, 900)], w=6, key="gr")
    if crowd == 0:
        signs = ("come back", "please", "sorry")
        spots = ((50, 900, 0.8), (265, 900, 0.8), (480, 900, 0.8))
    else:   # same clean row as the cold open, so the payoff reads as clearly
        signs = ("please", "sorry", "come back")
        spots = ((50, 900, 0.8), (265, 900, 0.8), (480, 900, 0.8))
    for part in ("body", "sign"):
        for i, (x, y, k) in enumerate(spots):
            b = 0.5 + 0.5 * math.sin(c.t * 5 + i * 1.3)
            kneeler(c.d, x, y, k, f"kn{i}", bow=b, sign=signs[i], part=part)
    if crowd == 0:
        m = s.setdefault("m", Mar(16, ANT, 640, 965, gap=48, speed=3.2, direction=1))
        m.draw(c.img, c.t, extra=suitcases(c.d))
        st(c, "PLEASE COME BACK", 540, 165, 100, at=q(c, "beg"), ang=-4)
    else:
        pop(c, "year 100", 180, 80, 80, at=0.1, col=RED, face=BRUSH)
        st(c, "COME BACK!", 680, 200, 100, at=q(c, "beg"), ang=5)
    c.camera(zoom=1.0, focus=(540, 520))


def cold(c):
    _beg(c, 0)


def beg(c):
    _beg(c, 1)


def question(c):
    s = c.state
    if "sw" not in s:
        g = np.random.default_rng(7)
        a, r = g.uniform(0, 2 * np.pi, 1500), 285 * np.sqrt(g.uniform(0, 1, 1500))
        s["sw"] = Swarm(ANT_S, np.column_stack([540 + r * np.cos(a), 580 + r * np.sin(a)]), start=0.0, end=3.8, speed=(7, 13), seed=8)
    globe(c.d, 540, 580, 300, "gl")
    s["sw"].draw(c.img, c.t)
    tw = q(c, "war")
    boom(c, 540, 580, 190, at=tw)
    pop(c, "WAR", 540, 580, 170, at=tw, col=RED, face=BRUSH, sfx=None)
    st(c, "ALL OF THEM", 540, 190, 100, at=q(c, "All"), ang=-4)
    te = q(c, "exact")
    if c.t > te:
        p = back((c.t - te) / 0.3)
        wblob(c.d, 860, 940, 60 * p, 60 * p, fill=WHITE, w=7, key="clk", off=(0, 0))
        wline(c.d, [(860, 940), (860, 940 - 45 * p)], w=7, col=RED, key="clh")
        wline(c.d, [(860, 940), (860 + 30 * p, 940)], w=7, key="clm")
        pop(c, "same second", 560, 945, 70, at=te)
    c.camera(zoom=1 + 0.06 * ease(c.t / c.T), focus=(540, 560))


def phone(c, px, py, sc):
    d = c.d
    wrect(d, px - 150 * sc, py - 270 * sc, px + 150 * sc, py + 270 * sc, fill=WHITE, w=max(5, 10 * sc), key="ph", off=(0, 0))
    wrect(d, px - 125 * sc, py - 220 * sc, px + 125 * sc, py + 220 * sc, fill=(245, 245, 235), w=max(3, 5 * sc), key="phs", off=(0, 0))
    k = StickPerson(px, py - 60 * sc, 0.3 * sc, "pk")
    k.draw(d, mood="panic", arms="up", t=c.t)
    g = np.random.default_rng(3)
    for i in range(14):
        x = px + g.uniform(-110, 110) * sc + 6 * math.sin(c.t * 5 + i)
        y = py + g.uniform(60, 200) * sc
        put(c.img, ANT_S, x, y, math.cos(i + c.t), math.sin(i))
    if sc > 0.7:
        text(d, px, py - 190 * sc, "1 min", int(54 * sc))


def trailer(c):
    tf = q(c, "full")
    k = ease((c.t - tf) / 0.6)
    px, py, sc = lerp(540, 200, k), lerp(480, 320, k), lerp(1.0, 0.55, k)
    phone(c, px, py, sc)
    st(c, "TRAILER", px, py + 40 * sc, int(110 * sc + 10), at=q(c, "trailer"), ang=-12)
    if c.t > tf:
        pop(c, "the full", 690, 220, 100, at=tf + 0.2)
        pop(c, "simulation", 690, 340, 120, at=tf + 0.5, col=RED, face=BRUSH, sfx=None)
    t0, t1 = q(c, "ten"), q(c, "million")
    labels = ["1s", "1m", "1h", "1d", "1w", "1mo", "1y", "10y", "100y", "1My"]
    if c.t > t0:
        g = ease((c.t - t0) / 0.5)
        wline(c.d, [(90, 720), (90 + 900 * g, 720)], w=9, key="tl")
        for i, lab in enumerate(labels):
            ti = t0 + (t1 - t0 + 0.4) * i / 9
            if c.t < ti:
                continue
            x = 110 + i * 96
            p = back((c.t - ti) / 0.25)
            c.once(f"tick{i}", "pop" if i % 3 == 0 else None)
            wblob(c.d, x, 720, 18 * p, 18 * p, fill=RED if i == 9 else YEL, w=5, key=f"tk{i}", off=(0, 0))
            text(c.d, x, 660 if i % 2 == 0 else 790, lab, int(46 * p))
        lead = min(9, int((c.t - t0) / max(0.3, (t1 - t0 + 0.4) / 9)))
        put(c.img, ANT, 110 + lead * 96 + 20 * math.sin(c.t * 4), 690, 1, 0)
    if c.t > t1 + 0.6:
        pop(c, "10 steps", 540, 920, 90, at=t1 + 0.6, col=RED, face=BRUSH)


def promise(c):
    d = c.d
    tl = q(c, "lose")
    wline(d, [(540, 120), (540, 960)], w=5, col=LIGHT, key="div")
    drop = ease((c.t - tl - 0.3) / 0.6)
    trophy(d, 270, 430 + 160 * drop, 1.3, key="tro", ang=0.5 * drop)
    if c.t > tl:
        wline(d, [(250, 300 + 160 * drop), (285, 360 + 160 * drop), (255, 410 + 160 * drop), (290, 470 + 160 * drop)], w=7, col=RED, key="crk")
    pop(c, "we win...", 270, 150, 80, at=0.3)
    pop(c, "...then lose?", 270, 820, 80, at=tl, col=RED, face=BRUSH)
    tk = q(c, "Kevin")
    if c.t > tk:
        wpoly(d, [(700, 600), (760, 470), (900, 440), (1000, 520), (1020, 600)], fill=(220, 240, 255), w=8, key="ice")
        flag(d, 880, 455, c.t, "zf", h=150, col=WHITE)
        text(d, 870, 550, "0 ants", 48)
        bx = lerp(560, 660, ease((c.t - tk) / (c.T - tk)))
        by = 690 + 8 * math.sin(c.t * 4)
        StickPerson(bx, by - 220, 0.42, "pk").draw(d, mood="happy", t=c.t)
        boat(d, bx, by - 20, 0.6, key="pb", sail=False)
        waves(d, 720, c.t, "pw", x0=560, x1=1040)
        pop(c, "kevin's plan", 800, 150, 74, at=tk)
    st(c, "NOT HOW HE THINKS", 540, 940, 80, at=q(c, "does"), ang=-4)


# ------------------------------------------------------------------ step 1
def decl(c):
    d, s = c.d, c.state
    s.setdefault("w", Wander(40, ANT_S, box=(60, 900, 1020, 1010), seed=2)).draw(c.img)
    ts = q(c, "smell")
    if c.t > ts:
        for i in range(6):
            age = (c.t - ts - i * 0.45)
            if age > 0:
                r = (age * 260) % 760
                wblob(d, 330, 450, r + 20, r * 0.8 + 16, w=6, col=GREEN, key=f"ph{i}", off=(0, 0))
    big_ant(d, 330, 680, 0.78, crown_on=False, key="dant")
    u = ease(c.t / 0.6)
    wrect(d, 560, 330, 980, 330 + 400 * u, fill=(250, 240, 210), w=8, key="scroll", off=(0, 0))
    if u > 0.9:
        text(d, 770, 400, "dear humans,", 56)
        text(d, 770, 530, "WAR.", 140, RED, BRUSH)
        text(d, 770, 660, "- the ants", 50)
    pop(c, "0:01", 860, 110, 100, at=0.1, col=RED, face=BRUSH)
    tp = q(c, "pheromones")
    pop(c, "pheromones", 330, 110, 90, at=tp, col=GREEN, face=BRUSH)
    if c.t > tp:
        arrow(d, 330, 170, 330, 260, col=GREEN, key="pha")


def count(c):
    d, s = c.d, c.state
    s.setdefault("w", Wander(60, ANT_S, box=(60, 900, 1020, 1010), seed=5)).draw(c.img)
    pop(c, "ants on earth:", 540, 80, 72, col=RED)
    counter(c, 540, 190, 20_000_000_000_000_000, at=q(c, "twenty"), dur=1.0, size=110)
    tf = q(c, "followed")
    pop(c, "20", 150, 470, 190, at=tf, col=RED, face=BRUSH)
    for i in range(15):
        ti = tf + 0.6 + i * 0.13
        if c.t < ti:
            continue
        r_, col_ = divmod(i, 5)
        x, y = 330 + col_ * 150, 370 + r_ * 150
        p = back((c.t - ti) / 0.25)
        c.once(f"z{i}", "pop" if i % 4 == 0 else None)
        wblob(d, x, y, 46 * p, 60 * p, w=10, key=f"zero{i}", off=(0, 0))
        a = c.t * 3 + i
        put(c.img, ANT_S, x + 40 * p * math.cos(a), y + 54 * p * math.sin(a), -math.sin(a), math.cos(a))
    pop(c, "fifteen zeros", 540, 840, 64, at=tf + 2.6, sfx=None)


def each(c):
    d, s = c.d, c.state
    xs = (140, 340, 540, 740, 940)
    pop(c, "÷ 8.2 billion people", 540, 80, 80, at=q(c, "eight"))
    t2 = q(c, "two")
    for i, x in enumerate(xs):
        name = "kevin" if i == 2 else f"p{i}"
        StickPerson(x, 370, 0.36, name).draw(d, mood="worried" if c.t > t2 else "calm", t=c.t)
        if c.t > t2:
            s.setdefault(f"w{i}", Wander(28, ANT_S, box=(x - 85, 545, x + 85, 625), seed=10 + i)).draw(c.img)
    pop(c, "2,400,000", 540, 750, 150, at=t2, col=RED, face=BRUSH)
    pop(c, "ants each", 540, 850, 70, at=t2 + 0.4, sfx=None)
    ti = q(c, "Including")
    if c.t > ti:
        text(d, 540, 250, "you", 70, RED)
        arrow(d, 540, 280, 540, 320, w=7, key="you", head=24)
        z = ease((c.t - ti) / 0.4)
        c.camera(zoom=1 + 0.35 * z, focus=(540, 560))
    st(c, "INCLUDING YOU.", 540, 930, 96, at=ti, ang=5)


CONTS = {"na": (250, 290, 150, 110), "sa": (330, 570, 75, 140), "eu": (560, 250, 70, 55),
         "af": (590, 480, 95, 140), "as": (800, 300, 190, 120), "au": (860, 650, 85, 60)}


def world(c, s, sprites=ANT_S, n=14, highlight=False, t_hi=0.0):
    d = c.d
    wrect(d, 50, 60, 1030, 980, fill=(205, 228, 250), w=7, key="ocean", off=(0, 0))
    for nm, (x, y, rx, ry) in CONTS.items():
        wblob(d, x, y, rx, ry, fill=(160, 205, 120), w=7, key="ct" + nm)
    wblob(d, 540, 900, 400, 58, fill=WHITE, w=7, key="anta", off=(0, 0))
    for i, (nm, (x, y, rx, ry)) in enumerate(CONTS.items()):
        s.setdefault("w" + nm, Wander(n, sprites, box=(x - rx * 0.65, y - ry * 0.6, x + rx * 0.65, y + ry * 0.6), seed=20 + i)).draw(c.img)


def antarctica(c):
    d, s = c.d, c.state
    world(c, s)
    ta = q(c, "Antarctica")
    if c.t > ta:
        p = back((c.t - ta) / 0.3)
        wblob(d, 540, 900, 440 * p, 90 * p, w=8, col=RED, key="ahi", off=(0, 0))
        z = ease((c.t - ta) / 0.6)
        c.camera(zoom=1 + 0.3 * z, focus=(540, 520 + 260 * z))
    tc = q(c, "Too")
    if c.t > tc:
        for i in range(14):
            x = 200 + (i * 53) % 680
            y = 700 + ((c.t - tc) * 120 + i * 37) % 200
            sparkle(d, x, y, 12, f"sn{i}")
    st(c, "ZERO ANTS", 540, 760, 100, at=q(c, "Zero"), ang=-5)


def kplan(c):
    d = c.d
    tk, tb = q(c, "Kevin"), q(c, "booking")
    k = StickPerson(280, 390, 0.78, "kevin")
    k.draw(d, mood="smug" if c.t > tb else "calm", arms="point" if c.t > tb else "down", t=c.t)
    if c.t > tk:
        text(d, 280, 230, "kevin", 70, RED)
    wrect(d, 440, 640, 1010, 680, fill=BROWN, w=7, key="desk")
    for x in (470, 980):
        wline(d, [(x, 680), (x, 960)], w=8, key=f"dl{x}")
    wrect(d, 560, 380, 900, 620, fill=(235, 245, 255), w=8, key="scr", off=(0, 0))
    wpoly(d, [(540, 620), (920, 620), (960, 650), (500, 650)], fill=LIGHT, w=6, key="kb")
    text(d, 730, 430, "flights to:", 52)
    text(d, 730, 510, "antarctica", 66, RED, BRUSH)
    if c.t > tb:
        p = back((c.t - tb) / 0.3)
        wrect(d, 660, 550, 800, 600, fill=GREEN, w=5, key="btn", off=(0, 0))
        text(d, 730, 575, "BOOKED", int(40 * p) if p > 0.2 else 6, WHITE)
        c.once("booked", "ding")
        x = -200 + (c.t - tb) * 420
        plane(d, x, 150, 0.9, key="kp")
    st(c, "REMEMBER THIS", 540, 860, 100, at=q(c, "Remember"), ang=-6)


# ------------------------------------------------------------------ step 2
def kitchen(c):
    d, s = c.d, c.state
    if "x" not in s:
        g = np.random.default_rng(4)
        s.update(x=g.uniform(-300, 800, 110), dir=g.choice([-1, 1], 110), y=g.uniform(560, 595, 110), sp=g.uniform(4, 8, 110))
    wrect(d, 90, 150, 400, 420, fill=(200, 230, 255), w=8, key="win", off=(0, 0))
    wline(d, [(245, 150), (245, 420)], w=6, key="winm")
    wline(d, [(90, 285), (400, 285)], w=6, key="winh")
    wrect(d, 800, 160, 1020, 1000, fill=WHITE, w=9, key="fridge", off=(0, 0))
    wline(d, [(800, 420), (1020, 420)], w=7, key="frl")
    wline(d, [(830, 300), (830, 380)], w=8, key="frh")
    wrect(d, -20, 600, 800, 650, fill=(185, 122, 87), w=8, key="top")
    wrect(d, 10, 650, 780, 1000, fill=(225, 170, 120), w=8, key="cab")
    for i, x in enumerate((50, 300, 550)):
        wrect(d, x, 690, x + 200, 960, w=6, key=f"door{i}")
    left = max(0, 6 - int(c.t * 1.4))
    wrect(d, 520, 470, 660, 600, fill=(230, 240, 250), w=7, key="jar", off=(0, 0))
    for i in range(left):
        wblob(d, 550 + (i % 3) * 40, 570 - (i // 3) * 40, 18, 16, fill=TAN, w=4, key=f"ck{i}")
    xs, ds = s["x"], s["dir"]
    xs += ds * s["sp"]
    wr = (xs < -60) | (xs > 760)
    xs[wr] = np.where(ds[wr] > 0, -50, 750)
    for x, dr, y in zip(xs, ds, s["y"]):
        put(c.img, ANT, x, y, dr, 0)
        if dr < 0:
            d.rectangle([x - 26, y - 24, x - 12, y - 12], fill=TAN, outline=INK, width=3)
    tsc = q(c, "scouting")
    if c.t > tsc:
        put(c.img, ANT_B, 200, 400, 1, 0)
        for dx in (0, 18):
            wblob(d, 236 + dx, 384, 9, 9, fill=INK, w=3, key=f"bino{dx}", off=(0, 0))
        bubble(d, 320, 320, "noted.", 50, key="nb")
    fall = q(c, "falls")
    st(c, "KITCHEN: FALLEN", 540, 120, 96, at=fall, ang=-4)
    if c.t > fall:
        flag(d, 590, 470, c.t, "kflag", h=40 + 110 * ease((c.t - fall) / 0.4))


NEST = (150, 830)
TRAIL = Route([(185, 800), (320, 760), (420, 640), (560, 610), (650, 510), (760, 460), (860, 360)])


def _nest_crumb(c):
    d = c.d
    wline(d, [(40, 860), (1040, 860)], w=6, key="gnd")
    wblob(d, NEST[0], NEST[1], 130, 70, fill=(170, 120, 70), w=8, key="nest")
    wblob(d, NEST[0] + 20, NEST[1] - 20, 26, 18, fill=INK, w=4, key="hole", off=(0, 0))
    wpoly(d, [(860, 300), (960, 290), (990, 380), (900, 410), (840, 370)], fill=TAN, w=8, key="crumb")
    for i, (x, y) in enumerate(((890, 330), (930, 360), (910, 380))):
        wblob(d, x, y, 6, 6, fill=BROWN, w=0, key=f"cd{i}", off=(0, 0))


def _scent(d, u0, u1, w=6, key="sc"):
    pts = TRAIL.upto(u0, u1, 60)
    for i in range(0, len(pts) - 1, 2):
        d.line([pts[i], pts[i + 1]], fill=GREEN, width=int(w))


def _followers(c, t0, every, n, speed=0.16, start_u=0.0):
    for i in range(n):
        age = c.t - t0 - i * every
        if age < 0:
            continue
        u = (age * speed + start_u) % 2
        if u < 1:
            x, y, dx, dy = TRAIL.at(u)
            put(c.img, ANT, x - 10, y - 10, dx, dy)
        else:
            x, y, dx, dy = TRAIL.at(2 - u)
            put(c.img, ANT, x + 10, y + 10, -dx, -dy)
            c.d.rectangle([x + 2, y - 8, x + 16, y + 6], fill=TAN, outline=INK, width=3)


def trail(c):
    d = c.d
    _nest_crumb(c)
    t1, t2 = q(c, "crumb") + 0.3, q(c, "others")
    if c.t < t1:
        x, y, dx, dy = TRAIL.at(c.t / t1)
        put(c.img, ANT_B, x, y - 12, dx, dy)
    elif c.t < t2:
        u = 1 - (c.t - t1) / (t2 - t1)
        _scent(d, u, 1)
        x, y, dx, dy = TRAIL.at(u)
        put(c.img, ANT_B, x, y - 12, -dx, -dy)
        d.rectangle([x - 14, y - 50, x + 6, y - 32], fill=TAN, outline=INK, width=3)
        for i in range(4):
            wx, wy, _, _ = TRAIL.at(u + 0.06 * (i + 1))
            wline(d, [(wx, wy - 20), (wx + 8, wy - 40), (wx - 4, wy - 60)], w=4, col=GREEN, key=f"wf{i}", amp=3)
    else:
        _scent(d, 0, 1)
        _followers(c, t2, 0.35, 26)
    ts = q(c, "scent")
    if c.t > ts:
        pop(c, "scent trail", 400, 470, 64, at=ts, col=GREEN, face=BRUSH)
    pop(c, "a road made of perfume", 540, 110, 84, at=q(c, "road"), col=RED, face=BRUSH)


def louder(c):
    d = c.d
    _nest_crumb(c)
    g = ease(c.t / (c.T * 0.85))
    _scent(d, 0, 1, w=6 + 22 * g)
    n = int(12 + 40 * g)
    for i in range(n):
        x, y, _, _ = TRAIL.at((i * 0.37) % 1)
        ph = (c.t * 1.5 + i * 0.3) % 1
        wline(d, [(x, y - 30 - 60 * ph), (x + 10, y - 50 - 60 * ph), (x - 4, y - 70 - 60 * ph)], w=4, col=GREEN, key=f"sm{i}", amp=2)
    _followers(c, 0.0, 0.1, 60, speed=0.2)
    wrect(d, 930, 470, 1000, 820, fill=WHITE, w=7, key="met", off=(0, 0))
    h = 340 * g
    wrect(d, 938, 812 - h, 992, 812, fill=GREEN, w=0, key="metf", off=(0, 0))
    text(d, 965, 860, "smell", 44)
    pop(c, "busier road = louder smell", 540, 110, 76, at=q(c, "busier"))
    st(c, "LOUDER", 760, 250, 110, at=q(c, "louder"), ang=8)


# ------------------------------------------------------------------ step 2: strength
def lift(c):
    tu = q(c, "Upside")
    f = clamp((c.t - tu) / 0.45)
    ky = math.cos(math.pi * f)
    if f > 0:
        c.once("flip", "whoosh")

    def scene(d):
        wline(d, [(60, 880), (1020, 870)], w=26, col=BROWN, key="br")
        for i, x in enumerate((140, 380, 640, 900)):
            wblob(d, x, 905, 50, 22, fill=GREEN, w=5, key=f"lf{i}")
        draw_ant(d, 520, 745, 420, 0, col=(150, 60, 20))
        wline(d, [(720, 745), (760, 610)], w=6, key="str")
    layer(c, scene, ky)
    by = 520 - 5 * ky          # block edge touches the string end (y=610 before the flip, y=430 after)
    bh = 95 * abs(ky)
    if bh > 8:
        wrect(c.d, 650, by - bh, 870, by + bh, fill=(160, 160, 170), w=8, key="blk", off=(0, 0))
        if abs(ky) > 0.4:
            text(c.d, 760, by, "×100", int(90 * abs(ky)), WHITE, BRUSH)
    pop(c, "weaver ant", 540, 80, 72, at=q(c, "weaver"))
    th = q(c, "hundred")
    if f < 0.5:
        pop(c, "100× its own weight", 540, 950, 74, at=th, col=RED, face=BRUSH)
    elif c.t > th:   # after the flip: same label, moved into the clear band between block and stamp (no second pop)
        text(c.d, 540, 720, "100× its own weight", 74, RED, BRUSH)
    tp = q(c, "photographed")
    if c.t > tp and f < 0.5:
        p = back((c.t - tp) / 0.3)
        cx, cy = 190, 285
        wrect(c.d, cx - 50 * p, cy - 92 * p, cx + 10 * p, cy - 58 * p, fill=GREY, w=6, key="camb", off=(0, 0))
        wrect(c.d, cx - 115 * p, cy - 62 * p, cx + 115 * p, cy + 70 * p, fill=GREY, w=7, key="cam", off=(0, 0))
        wblob(c.d, cx, cy + 4 * p, 52 * p, 52 * p, fill=WHITE, w=7, key="lens", off=(0, 0))
        wblob(c.d, cx, cy + 4 * p, 26 * p, 26 * p, fill=INK, w=4, key="lens2", off=(0, 0))
        wrect(c.d, cx + 62 * p, cy - 50 * p, cx + 98 * p, cy - 28 * p, fill=YEL, w=4, key="flsh", off=(0, 0))
        if c.t < tp + 0.35:
            sparkle(c.d, cx + 80, cy - 80, 50)
        c.flash("photo")
    st(c, "UPSIDE DOWN", 540, 880, 110, at=tu + 0.45, ang=-5, sfx="pop")


def elephant_scene(c):
    d = c.d

    def kev(dd):
        StickPerson(540, 577, 0.72, "kevin").draw(dd, mood="panic", arms="up", t=c.t)
    wrect(d, -30, -30, 1110, 125, fill=(190, 160, 120), w=8, key="ceil")
    for i in range(12):
        wline(d, [(i * 95, 125), (i * 95 + 50, 60)], w=4, key=f"hat{i}")
    layer(c, kev, -1)
    sw = 14 * math.sin(c.t * 3)
    for sg in (-1, 1):
        wline(d, [(540 + sg * 80, 492), (540 + sg * 100 + sw, 560)], w=6, key=f"rope{sg}")
    elephant(d, 520 + sw, 660, 0.85, t=c.t)
    pop(c, "ant strength, human size", 540, 935, 68, at=0.3, col=RED, face=BRUSH)
    c.camera(zoom=1.0 + 0.05 * ease(c.t / c.T), focus=(540, 520))


def sandwich_scene(c):
    d, s = c.d, c.state
    wline(d, [(40, 770), (1040, 770)], w=6, key="g")
    tw = q(c, "watches")
    StickPerson(190, 420, 0.7, "kevin").draw(d, mood="worried", arms="wave" if c.t > tw else "down", t=c.t)
    m = s.setdefault("m", Mar(9, ANT, 560, 752, gap=40, speed=3.2, direction=1))
    m.draw(c.img, c.t)
    cx = m.leader - 160
    if cx < 1300:
        sandwich(d, cx, 700, 150)
    if c.t > tw:
        bubble(d, 300, 160, "bye...", 56, key="bye")
    st(c, "NOT COMING BACK", 650, 330, 96, at=q(c, "not"), ang=6)
    to = q(c, "Or")
    pop(c, "...or is it? (step 8)", 560, 910, 72, at=to, col=RED, face=BRUSH)


# ------------------------------------------------------------------ step 3
def lights(c):
    d, s = c.d, c.state
    wrect(d, 40, 60, 1040, 760, fill=(95, 110, 170), w=0, key="sky", off=(0, 0))
    wblob(d, 880, 170, 60, 60, fill=(250, 245, 200), w=5, key="moon", off=(0, 0))
    if "win" not in s:
        g = np.random.default_rng(3)
        bl = [(60, 380, 200), (210, 250, 340), (360, 430, 470), (490, 200, 640), (660, 330, 780), (800, 280, 900), (920, 420, 1020)]
        wins = []
        for bi, (x0, top, x1) in enumerate(bl):
            for yy in range(top + 40, 900, 80):
                for xx in range(x0 + 25, x1 - 30, 50):
                    wins.append((xx, yy, 0.4 + (xx / 1080) * (c.T * 0.75) + g.uniform(0, 0.5)))
        s.update(bl=bl, win=wins)
    for bi, (x0, top, x1) in enumerate(s["bl"]):
        wrect(d, x0, top, x1, 1000, fill=(150, 150, 165), w=7, key=f"bd{bi}")
    for i, (x, y, off) in enumerate(s["win"]):
        on = c.t < off
        d.rectangle([x, y, x + 26, y + 36], fill=YEL if on else (60, 62, 80))
        if not on and c.t - off < 0.05 and i % 9 == 0:
            c.once(f"off{i}", "bonk")
    g = np.random.default_rng(9)
    for i in range(20):
        bx = s["bl"][i % 7]
        x = g.uniform(bx[0] + 20, bx[2] - 20)
        y = 1000 - ((c.t * 60 + i * 47) % (1000 - bx[1]))
        put(c.img, ANT_S, x, y, 0, -1)
    st(c, "NOT MADE UP", 540, 130, 110, at=q(c, "isn't"), ang=-6)


def zap(c):
    d, s = c.d, c.state
    wrect(d, 90, 250, 520, 860, fill=(235, 235, 225), w=10, key="box", off=(0, 0))
    for i, (col, y) in enumerate(((RED, 400), (BLUE, 560), (INK, 720))):
        wline(d, [(90, y), (230, y + 30), (380, y - 20), (520, y + 10)], w=10, col=col, key=f"wire{i}")
    s.setdefault("w", Wander(45, ANT_RED, box=(110, 270, 500, 840), seed=4)).draw(c.img)
    for i, ts in enumerate((1.0, 2.2, 3.1, 4.4, 5.3, 6.5, 7.6)):
        if 0 < c.t - ts < 0.18:
            x, y = 150 + (i * 97) % 330, 320 + (i * 151) % 480
            starburst(d, x, y, 70, 1, key=f"spk{i}")
            c.flash(f"spk{i}", (255, 240, 120))
    pop(c, "fire ants + crazy ants", 540, 110, 76, at=q(c, "Fire"))
    checklist(c, [("switches", q(c, "switches")), ("traffic lights", q(c, "traffic")), ("AC units", q(c, "air"))],
              x=560, y=380, gap=160, size=56, mark="tick")
    tsh = q(c, "short")
    boom_t(c, 305, 555, 170, at=tsh, dur=1.5)
    if c.t < tsh + 1.5:
        pop(c, "ZAP!", 305, 555, 120, at=tsh, col=RED, face=BRUSH, sfx=None)


def alarm(c):
    d, s = c.d, c.state
    if "s1" not in s:
        g = np.random.default_rng(2)
        def ring(n, r0, r1):
            a, r = g.uniform(0, 2 * np.pi, n), g.uniform(r0, r1, n)
            return np.column_stack([540 + r * np.cos(a), 560 + r * 0.9 * np.sin(a)])
        tr = q(c, "rush"); tc = q(c, "call")
        s["s1"] = Swarm(ANT_S, ring(350, 170, 260), start=tr, end=tr + 2.0, speed=(8, 13), seed=3)
        s["s2"] = Swarm(ANT_S, ring(700, 230, 380), start=tc, end=tc + 2.2, speed=(9, 15), seed=4)
    ta = q(c, "alarm")
    if c.t > ta:
        for i in range(5):
            r = ((c.t - ta) * 300 + i * 120) % 600
            wblob(d, 540, 560, 150 + r, 140 + r * 0.9, w=6, col=RED, key=f"al{i}", off=(0, 0))
    wrect(d, 400, 440, 680, 680, fill=(235, 235, 225), w=10, key="jb", off=(0, 0))
    wpoly(d, [(560, 460), (490, 570), (545, 570), (515, 660), (600, 540), (545, 540)], fill=YEL, w=6, key="bolt")
    s["s1"].draw(c.img, c.t)
    s["s2"].draw(c.img, c.t)
    for nm, w_ in (("z1", "zapped"), ("z2", "too")):
        tz = q(c, w_)
        if 0 < c.t - tz < 0.3:
            starburst(d, 540, 560, 200, 1, key=nm)
            c.once(nm, "crash")
            c.flash(nm, (255, 240, 120))
    pop(c, "HELP!", 540, 300, 100, at=ta, col=RED, face=BRUSH)
    st(c, "CHAIN REACTION", 540, 920, 100, at=q(c, "call") + 0.4, ang=-4)


def traffic(c):
    d, s = c.d, c.state
    wline(d, [(540, 700), (540, 990)], w=16, key="pole")
    wrect(d, 420, 100, 660, 700, fill=(70, 70, 75), w=9, key="tl", off=(0, 0))
    for i, (y, col) in enumerate(((210, (250, 140, 140)), (400, (250, 230, 150)), (590, (150, 220, 150)))):
        wblob(d, 540, y, 80, 80, fill=col, w=6, key=f"lamp{i}", off=(0, 0))
        s.setdefault(f"w{i}", Wander(26, ANT_S, box=(475, y - 60, 605, y + 60), seed=i)).draw(c.img)
    car(d, 200, 930, 0.9, RED, "c1")
    car(d, 880, 930, 0.9, BLUE, "c2")
    pop(c, "honk", 200, 790, 60, at=0.6)
    pop(c, "honk!", 880, 790, 60, at=1.1)
    st(c, "100% ANTS", 800, 330, 76, at=1.3, ang=10)


def cost(c):
    d, s = c.d, c.state
    rows = s.setdefault("rows", [Mar(18, ANT, 1100 + i * 120, y, gap=70, speed=4 + i, direction=-1) for i, y in enumerate((560, 700, 840))])

    def bill(x, y, i):
        wrect(d, x - 40, y - 52, x + 30, y - 18, fill=(150, 210, 140), w=4, key=f"bl{i % 5}", off=(0, 0))
        text(d, x - 5, y - 36, "$", 40, (30, 90, 30))
    for m in rows:
        m.draw(c.img, c.t, extra=bill)
    pop(c, "fire ants cost the US", 540, 90, 72)
    tb = q(c, "billions")
    pop(c, "$ BILLIONS", 540, 230, 170, at=tb, col=(30, 130, 40), face=BRUSH)
    pop(c, "every year", 540, 360, 66, at=tb + 0.5, sfx=None)
    st(c, "AND THAT'S PEACETIME", 540, 950, 84, at=q(c, "peace"), ang=-4)


def airport(c):
    d = c.d
    td, tc, tca = q(c, "delayed"), q(c, "cancelled"), q(c, "carried")
    wline(d, [(40, 950), (1040, 950)], w=6, key="g")
    StickPerson(170, 620, 0.6, "kevin").draw(d, mood="panic" if c.t > tc else "worried", t=c.t)
    wrect(d, 220, 830, 290, 930, fill=(150, 95, 50), w=6, key="bag")
    fall = ease((c.t - tca) / 0.35)
    slide = max(0.0, c.t - tca - 0.4) * 380
    ox, oy = slide, 480 * fall
    if fall > 0.99:
        c.once("bfall", "thud")
    x0, y0 = 330 + ox, 140 + oy
    wrect(d, x0, y0, x0 + 650, y0 + 320, fill=(50, 55, 70), w=9, key="board", off=(0, 0))
    text(d, x0 + 325, y0 + 55, "departures", 56, WHITE)
    text(d, x0 + 170, y0 + 170, "antarctica", 58, YEL)
    status, col = ("on time", (150, 230, 150))
    if c.t > td:
        status, col = ("DELAYED", ORANGE)
    if c.t > tc:
        status, col = ("CANCELLED", RED)
    text(d, x0 + 480, y0 + 170, status, 58 if status != "CANCELLED" else 52, col, BRUSH if c.t > td else HAND)
    if c.t > tca:
        for i in range(14):
            put(c.img, ANT, x0 + 20 + i * 46, 940 if fall > 0.99 else y0 + 335, 1, 0)
        if fall > 0.99:
            pop(c, "carried away", 700, 200, 90, at=tca + 0.4, col=RED, face=BRUSH)


# ------------------------------------------------------------------ step 4
def day(c):
    d, s = c.d, c.state
    t2, ta = q(c, "two"), q(c, "Alone")
    for r, y in enumerate((260, 540, 820)):
        for col, x in enumerate((210, 540, 870)):
            i = r * 3 + col
            nm = "kevin" if i == 4 else f"d{i}"
            StickPerson(x, y - 90, 0.24, nm).draw(d, mood="panic" if c.t > ta else "worried", arms="up" if c.t > ta else "down", t=c.t)
            s.setdefault(f"w{i}", Wander(22, ANT_S, box=(x - 100, y + 12, x + 100, y + 48), seed=30 + i)).draw(c.img)
    pop(c, "every human vs 2,400,000 ants", 540, 70, 64, at=t2)
    if c.t > ta:
        z = ease((c.t - ta) / 0.5)
        c.camera(zoom=1 + 1.0 * z, focus=(540, 520))
        st(c, "ALONE.", 540, 360, 70, at=ta, ang=-5)


def run(c):
    d, s = c.d, c.state
    wline(d, [(40, 800), (1040, 800)], w=7, key="g")
    for i in range(8):
        x = (1100 - (c.t * 700 + i * 140) % 1200)
        wline(d, [(x, 830), (x + 60, 830)], w=5, key=f"gd{i}")
    for i in range(6):
        y = 470 + i * 50
        wline(d, [(380 - 40 * (i % 2), y), (540 - 20 * (i % 3), y)], w=5, key=f"sl{i}")
    runner(d, 690, 430 + 10 * abs(math.sin(c.t * 18)), 0.78, c.t, "kev")
    g = np.random.default_rng(5)
    for i in range(45):
        x = 60 + g.uniform(0, 280) + 12 * math.sin(c.t * 9 + i)
        put(c.img, ANT, x, 790 - g.uniform(0, 30), 1, 0)
    if c.t - int(c.t / 0.5) * 0.5 < 0.25:
        dust(d, 600, 800, ((c.t * 4) % 1), key="rd")
    st(c, "BAD IDEA", 300, 230, 100, at=q(c, "Bad"), ang=-6)
    tsh = q(c, "Saharan")
    if c.t > tsh:
        x = -150 + ((c.t - tsh) * 1900) % 1500
        for i in range(5):
            wline(d, [(x - 420 + i * 30, 740 + i * 10), (x - 60, 740 + i * 10)], w=5, col=GREY, key=f"ss{i}")
        put(c.img, ANT_SIL, x, 760, 1, 0)
        pop(c, "saharan silver ant", 700, 110, 72, at=tsh, col=GREY, face=BRUSH)
    pop(c, "100+ body lengths a second", 540, 920, 72, at=q(c, "hundred"), col=RED, face=BRUSH)


def runkm(c):
    d = c.d
    t7, tn = q(c, "seven"), q(c, "nine")
    f1 = 0.85 * ease((c.t - t7 + 0.3) / 1.0)
    f2 = 9 / 800 * ease((c.t - tn + 0.3) / 0.5) + 0.004 * math.sin(c.t * 20)
    dial(d, 290, 480, 210, f1, key="d1")
    dial(d, 790, 480, 210, f2, key="d2")
    text(d, 290, 560, "silver ant,", 54)
    text(d, 290, 620, "at kevin size", 54)
    text(d, 790, 560, "kevin", 60)
    pop(c, "~680 km/h", 290, 760, 100, at=t7, col=RED, face=BRUSH)
    pop(c, "9 km/h", 790, 760, 100, at=tn, face=BRUSH)
    runner(d, 790, 880, 0.18, c.t, "mini")
    st(c, "HE CAN'T", 540, 140, 110, at=q(c, "can't"), ang=-5)


def sim(c):
    d, s = c.d, c.state
    k = s.setdefault("k", StickPerson(540, 360, 0.85, "kevin"))
    sw = s.setdefault("sw", Swarm(ANT_S, k.targets(1000, seed=4), start=0.6, end=c.T * 0.6, speed=(2.2, 3.6), seed=6))
    wrect(d, 50, 50, 1030, 990, w=6, key="frame", off=(0, 0))
    if int(c.t * 2) % 2 == 0:
        wblob(d, 100, 100, 18, 18, fill=RED, w=0, key="rec", off=(0, 0))
    text(d, 180, 100, "REC", 54, RED)
    text(d, 650, 100, "simulation #2", 64)
    wline(d, [(140, 800), (940, 800)], w=6, key="g")
    frac = sw.arrived_frac()
    k.draw(d, mood="panic" if frac > 0.1 else "worried", arms="up" if frac > 0.1 else "down", t=c.t * 0.3)
    sw.draw(c.img, c.t)
    st(c, "TAKE 2", 800, 300, 100, at=q(c, "again"), ang=8)
    pop(c, "now in slow motion", 540, 900, 70, at=q(c, "slower"), col=RED, face=BRUSH)
    c.camera(zoom=1 + 0.15 * ease(c.t / c.T), focus=(540, 520))


def buried(c):
    d, s = c.d, c.state
    if "sw" not in s:
        g = np.random.default_rng(11)
        a, r = g.uniform(math.pi, 2 * math.pi, 1800), np.sqrt(g.uniform(0, 1, 1800))
        tg = np.column_stack([540 + 330 * r * np.cos(a), 800 + 260 * r * np.sin(a)])
        s["sw"] = Swarm(ANT_S, tg, start=0.0, end=0.4, speed=(25, 40), seed=12)
    wline(d, [(40, 805), (1040, 805)], w=6, key="g")
    wblob(d, 540, 800, 330, 250, fill=(80, 50, 30), w=0, key="mound", off=(0, 0))
    d.rectangle([0, 808, STAGE_W, STAGE_H], fill=WHITE)
    s["sw"].draw(c.img, c.t)
    jig = 6 * math.sin(c.t * 25)
    wline(d, [(560, 560), (585 + jig, 470)], w=12, key="arm")
    wblob(d, 590 + jig, 450, 30, 26, fill=WHITE, w=8, key="fist", off=(0, 0))
    wline(d, [(588 + jig, 430), (592 + jig, 392)], w=10, key="thumb")
    for i, (x, y) in enumerate(((240, 650), (840, 660), (400, 520), (700, 540))):
        if int(c.t * 6 + i) % 2:
            wline(d, [(x - 20, y), (x, y - 20), (x + 20, y), (x + 40, y - 20)], w=5, col=RED, key=f"itch{i}")
    tf = q(c, "fine")
    if c.t > tf:
        bubble(d, 780, 330, "i'm fine.", 58, key="fine")
    st(c, "EXTREMELY ITCHY", 540, 130, 100, at=q(c, "itchy"), ang=-4)


def driver(c):
    d, s = c.d, c.state
    rows = s.setdefault("rows", [Mar(40, ANT_RED, 1100 + i * 80, y, gap=40, speed=sp, direction=-1)
                                 for i, (y, sp) in enumerate(((430, 5), (600, 6), (770, 4.5)))])
    for m in rows:
        m.draw(c.img, c.t)
    counter(c, 540, 120, 20_000_000, at=q(c, "twenty"), dur=1.0, size=130, fmt="{:,}+", face=BRUSH, col=RED)
    pop(c, "ants in ONE colony", 540, 240, 66, at=q(c, "twenty") + 0.6, sfx=None)
    tm = q(c, "march")
    if c.t > tm:
        lead = rows[1].leader
        if lead > -100:
            flag(d, lead, 590, c.t, "dflag", h=120)
        if c.t - tm < 0.7:
            dust(d, 900, 800, ease((c.t - tm) / 0.7), key="dd")
    te, tsl = q(c, "eat"), q(c, "slow")
    if c.t > te:
        sx = 200 - (c.t - te) * 6
        snail(d, sx, 940, 0.8, t=c.t)
    st(c, "TOO SLOW", 520, 920, 90, at=tsl, ang=-5)


def dracula(c):
    d = c.d
    snaps = [q(c, "snap"), q(c, "fastest")]
    closed = 0.0
    for ts in snaps:
        if c.t >= ts:
            closed = 1.0 - clamp((c.t - ts - 0.6) / 0.8)
    for sg in (-1, 1):
        pv = (540 + sg * 90, 600)
        a = math.radians(90 + sg * 35 - sg * 63 * closed)
        L = 290
        mid = (pv[0] + L * 0.55 * math.cos(a) + sg * 30, pv[1] + L * 0.55 * math.sin(a))
        tip = (pv[0] + L * math.cos(a), pv[1] + L * math.sin(a))
        wline(d, [pv, mid, tip], w=34, col=INK, key=f"jaw{sg}")
        wline(d, [pv, mid, tip], w=22, col=(150, 60, 20), key=f"jaw{sg}", amp=0)
    wblob(d, 540, 430, 240, 210, fill=(150, 60, 20), w=10, key="dh")
    for sg in (-1, 1):
        wline(d, [(540 + sg * 80, 240), (540 + sg * 160, 120), (540 + sg * 230, 150)], w=10, key=f"dan{sg}")
        wblob(d, 540 + sg * 110, 390, 40, 40, fill=WHITE, w=7, key=f"de{sg}", off=(0, 0))
        d.ellipse([540 + sg * 110 - 12, 385, 540 + sg * 110 + 12, 409], fill=INK)
    for ts in snaps:
        if 0 <= c.t - ts < 0.5:
            speedlines(d, 540, 820, 120, 700, 40, "dsl")
            c.camera(zoom=1.15, focus=(540, 700))
    boom_t(c, 540, 860, 130, at=snaps[0])
    pop(c, "dracula ant", 880, 210, 60, at=0.2)
    pop(c, "90 m/s", 540, 90, 130, at=q(c, "ninety"), col=RED, face=BRUSH)
    st(c, "FASTEST APPENDAGE EVER MEASURED", 540, 960, 70, at=snaps[1], ang=-3)


def hold(c):
    d = c.d
    n = min(4, int(c.t / 0.45))
    for i in range(n):
        c.once(f"tally{i}", "ding")
    scoreboard(d, "ANTS", "HUMANS", str(n), "0")
    th = q(c, "hold")
    if c.t > th:
        p = back((c.t - th) / 0.3)
        for dx in (-50, 50):
            wrect(d, 540 + dx - 28 * p, 640, 540 + dx + 28 * p, 640 + 160 * p, fill=RED, w=6, key=f"pz{dx}", off=(0, 0))
        st(c, "HOLD THAT THOUGHT", 540, 890, 90, at=th + 0.3, ang=-4)
    tm = q(c, "math")
    if c.t > tm:
        wrect(d, 860, 620, 1000, 820, fill=LIGHT, w=7, key="calc", off=(0, 0))
        wrect(d, 880, 640, 980, 690, fill=(200, 230, 200), w=4, key="cs", off=(0, 0))
        for i in range(6):
            wrect(d, 885 + (i % 3) * 32, 710 + (i // 3) * 45, 905 + (i % 3) * 32, 735 + (i // 3) * 45, w=3, key=f"cb{i}", off=(0, 0))
        pop(c, "step 6", 930, 580, 56, at=tm, col=RED)


# ------------------------------------------------------------------ step 5
def week(c):
    d, s = c.d, c.state
    n = 96
    if "p" not in s:
        g = np.random.default_rng(14)
        s["p"] = np.column_stack([g.uniform(90, 990, n), g.uniform(330, 960, n)])
        s["h"] = g.uniform(0, 2 * np.pi, n)
        s["g"] = g
        gx, gy = np.meshgrid(np.arange(12), np.arange(8))
        s["tg"] = np.column_stack([150 + gx.ravel() * 66, 400 + gy.ravel() * 70]).astype(float)
    ta = q(c, "agree")
    P = s["p"]
    if c.t < ta:
        s["h"] += s["g"].normal(0, 0.25, n)
        v = np.column_stack([np.cos(s["h"]), np.sin(s["h"])]) * 3
        P += v
        P[:, 0] = 90 + (P[:, 0] - 90) % 900
        P[:, 1] = 330 + (P[:, 1] - 330) % 630
    else:
        drift = np.array([(c.t - ta) * 40, 0])
        v = s["tg"] + drift - P
        P += v * 0.12
        v = np.where(np.abs(v).sum(1, keepdims=True) < 4, np.array([1.0, 0.0]), v)
    for i, ((x, y), (vx, vy)) in enumerate(zip(P, v)):
        put(c.img, KINDS[i % 4], x, y, vx, vy)
    counter(c, 540, 110, 14_000, at=q(c, "fourteen"), dur=1.0, size=130, fmt="{:,}+", face=BRUSH, col=RED)
    pop(c, "kinds of ants", 540, 220, 64, at=q(c, "fourteen") + 0.5, sfx=None)
    if c.t > ta + 0.8:
        lx = P[:, 0].max() + 30
        flag(d, min(lx, 1000), 400, c.t, "wf", h=110)
    st(c, "ALL AGREE", 540, 660, 120, at=ta + 0.9, ang=-6)


def team(c):
    d = c.d
    for i, y in enumerate((520, 680, 840)):
        wrect(d, 140 + i * 40 - 40, y, 940 - i * 40 + 40, y + 50, fill=(210, 190, 160), w=7, key=f"bench{i}")
        for j in range(9 - i):
            x = 200 + i * 40 + j * (600 - i * 80) / max(1, 8 - i)
            put(c.img, KINDS_B[(i + j) % 4], x, y - 22 + 4 * math.sin(c.t * 6 + j), 1 if j % 2 else -1, 0)
    wrect(d, 160, 140, 920, 330, fill=WHITE, w=9, key="banner", off=(0, 0))
    text(d, 540, 235, "TEAM ANT", 140, RED, BRUSH)
    if c.t > 1.4:
        c.flash("photo")
        c.once("click", "pop")
        for i, (x, y) in enumerate(((120, 420), (960, 430), (540, 400))):
            sparkle(d, x, y, 34, f"tsp{i}")
    c.camera(zoom=1 + 0.06 * ease(c.t / c.T))


def coast_y(x):
    return 600 + 60 * math.sin(x / 90) + 25 * math.sin(x / 37)


def super_(c):
    d, s = c.d, c.state
    pts = [(x, coast_y(x)) for x in range(40, 1061, 30)]
    wpoly(d, [(40, 60)] + pts + [(1040, 60)], fill=(235, 210, 160), w=0, key="land", off=(0, 0))
    wpoly(d, [(40, 1000)] + pts + [(1040, 1000)], fill=(190, 220, 250), w=0, key="sea", off=(0, 0))
    wline(d, pts, w=8, key="coast")
    for i in range(3):
        waves(d, 800 + i * 70, c.t + i, f"sw{i}", x0=60, x1=1020, amp=8)
    for i in range(26):
        ti = 0.3 + i * 0.13
        if c.t < ti:
            continue
        x = 70 + i * 36
        y = coast_y(x) - 34
        wblob(d, x, y, 16, 10, fill=BROWN, w=4, key=f"ns{i}", off=(0, 0))
        put(c.img, ANT_S, x + 12 * math.cos(c.t * 3 + i), y - 14 + 6 * math.sin(c.t * 3 + i), -math.sin(c.t * 3 + i), 1)
    tm = q(c, "Nests")
    if c.t > tm:
        g = np.random.default_rng(1)
        for i in range(70):
            if c.t < tm + i * 0.02:
                break
            x = g.uniform(70, 1010)
            y = g.uniform(300, coast_y(x) - 60)
            wblob(d, x, y, 9, 6, fill=BROWN, w=3, key=f"in{i}", off=(0, 0))
    pop(c, "southern europe", 540, 110, 72, at=q(c, "southern"))
    tt = q(c, "thousands")
    if c.t > tt:
        g_ = ease((c.t - tt) / 0.6)
        arrow(d, 540, 260, 540 - 440 * g_, 260, col=RED, key="ra")
        arrow(d, 540, 260, 540 + 440 * g_, 260, col=RED, key="rb")
        pop(c, "thousands of km", 540, 200, 70, at=tt, col=RED, face=BRUSH, sfx=None)
    to = q(c, "One")
    st(c, "ONE GIANT FAMILY", 540, 870, 100, at=to, ang=-4)
    if c.t > to:
        heart(d, 900, 760 - (c.t - to) * 30, 2.4, key="h1")


def global_(c):
    d, s = c.d, c.state
    tt = q(c, "together")
    g = ease((c.t - tt) / 0.8)
    spots = (((250, 380), (400, 500), "europe", RED), ((830, 380), (680, 500), "california", ORANGE), ((540, 790), (540, 720), "japan", PURPLE))
    for i, ((x0, y0), (x1, y1), nm, col) in enumerate(spots):
        x, y = lerp(x0, x1, g), lerp(y0, y1, g)
        wblob(d, x, y, 170, 170, fill=WHITE, w=8, col=col, key=f"gc{i}", off=(0, 0))
        s.setdefault(f"p{i}", Pocket(24, 120, seed=i)).draw(c.img, x, y + 20, ANT)
        text(d, x, y + 205 if i == 2 else y - 205, nm, 54, col)
    tdn = q(c, "didn't")
    if c.t > tdn:
        for i in range(6):
            hy = 560 - ((c.t - tdn) * 120 + i * 60) % 420
            heart(d, 380 + i * 60, hy, 2.0, key=f"hh{i}")
    st(c, "NO FIGHT", 540, 110, 100, at=q(c, "fight"), ang=-5)


def tp(c):
    d = c.d
    wline(d, [(540, 60), (540, 980)], w=6, col=LIGHT, key="div")
    pop(c, "ants:", 270, 90, 80, at=0.1, col=RED, face=BRUSH)
    globe(d, 270, 420, 180, "tg")
    for i, (x, y) in enumerate(((190, 330), (350, 380), (280, 520))):
        flag(d, x, y, c.t + i, f"tf{i}", h=90)
    pop(c, "1 army", 270, 700, 70, at=0.4)
    pop(c, "3 continents", 270, 790, 70, at=0.8)
    th = q(c, "Humans")
    pop(c, "humans:", 810, 90, 80, at=th, col=RED, face=BRUSH)
    if c.t > th:
        pull = 14 * math.sin(c.t * 6)
        StickPerson(660 - pull, 420, 0.42, "h1").draw(d, mood="worried", arms="point", t=c.t)
        StickPerson(960 + pull, 420, 0.42, "h2").draw(d, mood="worried", arms="up", t=c.t)
        wblob(d, 810, 620, 46, 40, fill=WHITE, w=7, key="roll", off=(0, 0))
        wblob(d, 810, 620, 14, 12, fill=LIGHT, w=4, key="rollh", off=(0, 0))
        wline(d, [(740 - pull, 470), (790, 600)], w=14, col=INK, key="sh1")
        wline(d, [(740 - pull, 470), (790, 600)], w=8, col=WHITE, key="sh1", amp=0)
        wline(d, [(830, 650), (900, 720), (912 + pull, 620)], w=14, col=INK, key="sh2")
        wline(d, [(830, 650), (900, 720), (912 + pull, 620)], w=8, col=WHITE, key="sh2", amp=0)
        bubble(d, 680, 230, "over!", 52, key="b1")
        bubble(d, 900, 190, "under!", 52, key="b2", tail="right")
    if c.t > th + 1.5:
        pop(c, "0 agreement", 810, 860, 70, at=th + 1.5, col=RED)


def kboat(c):
    d = c.d
    bob = 10 * math.sin(c.t * 3)
    for i in range(4):
        waves(d, 720 + i * 75, c.t + i * 0.7, f"kw{i}", amp=10)
    k = StickPerson(520, 470 + bob, 0.52, "kevin")
    k.draw(d, mood="worried", arms="wave", t=c.t * 2)
    for i in range(7):
        wblob(d, 500 + (i * 37) % 60, 560 + bob + (i * 53) % 160, 6, 6, fill=RED, w=0, key=f"itch{i}", off=(0, 0))
    boat(d, 520, 720 + bob, 1.1, key="kb", sail=False)
    wline(d, [(690, 700 + bob), (760, 650 + bob)], w=4, key="tagl")
    wrect(d, 740, 600 + bob, 880, 660 + bob, fill=WHITE, w=5, key="tag", off=(0, 0))
    text(d, 810, 630 + bob, "SOLD", 44, RED)
    tg = q(c, "gives")
    if c.t > tg:
        plane(d, 220, 170, 0.8, key="np")
        p = ease((c.t - tg) / 0.3)
        wline(d, [(110, 90), (110 + 220 * p, 90 + 160 * p)], w=12, col=RED, key="nx1")
        wline(d, [(330, 90), (330 - 220 * p, 90 + 160 * p)], w=12, col=RED, key="nx2")
    st(c, "NEVER BEEN ON A BOAT", 600, 960 - 40, 76, at=q(c, "never"), ang=-4)


# ------------------------------------------------------------------ step 6
def month(c):
    d, s = c.d, c.state
    tw = q(c, "weighs")
    if "sw" not in s:
        g = np.random.default_rng(3)
        tg = np.column_stack([850 + g.uniform(-100, 100, 400), 760 - 40 * g.uniform(0, 1, 400) - 6])
        s["sw"] = Swarm(ANT_S, tg, start=tw, end=tw + 2.0, speed=(10, 16), seed=4, edges="right")
    frac = s["sw"].arrived_frac() if c.t > tw else 0
    pans = balance(d, 540, 560, -0.05 - 0.1 * frac)
    s["sw"].tg[:, 1] = pans[1][1] + 10 - 40 * np.random.default_rng(3).uniform(0, 1, 400)
    s["sw"].draw(c.img, c.t)
    k = StickPerson(150, 430, 0.55, "kevin")
    k.draw(d, mood="worried", t=c.t)
    wrect(d, 110, 520, 200, 640, fill=WHITE, w=5, key="coat", off=(0, 0))
    wrect(d, 215, 560, 275, 640, fill=(250, 240, 200), w=5, key="clip", off=(0, 0))
    pop(c, "finally:", 540, 90, 70, at=0.2)
    pop(c, "weigh the ants", 540, 190, 110, at=tw, col=RED, face=BRUSH)


def _heads_pile(d, cx, cy, key):
    for i in range(14):
        r, j = divmod(i, 5)
        x = cx - 100 + j * 50 + r * 20
        y = cy - 20 - r * 40
        if r < 3:
            wblob(d, x, y, 22, 20, fill=WHITE, w=5, key=f"{key}{i}", off=(0, 0))


def weigh(c):
    d, s = c.d, c.state
    tw = q(c, "weigh")
    tilt = 0.22 * ease((c.t - tw) / 1.0) + 0.02 * math.sin(c.t * 5) * ease((c.t - tw) / 1.0)
    (lx, ly), (rx, ry) = balance(d, 540, 500, tilt)
    _heads_pile(d, lx, ly, "hp")
    g = np.random.default_rng(1)
    for i in range(30):
        put(c.img, ANT_S, rx - 90 + g.uniform(0, 180), ry - 8 - g.uniform(0, 26), math.cos(i + c.t), math.sin(i))
    text(d, lx, ly + 100, "all humans", 54)
    text(d, rx, ry + 100, "all ants", 54)
    pop(c, "2022 study", 540, 90, 70, at=q(c, "twenty"))
    pop(c, "ants = 1/5 of us", 540, 960, 96, at=q(c, "fifth"), col=RED, face=BRUSH)


def share(c):
    d, s = c.d, c.state
    tf = q(c, "five")
    k = StickPerson(290, 330, 0.72, "kevin")
    k.draw(d, mood="smug" if c.t > tf else "calm", t=c.t)
    for i, (x0, lab) in enumerate(((180, "100%"), (640, "20%"))):
        wrect(d, x0, 690, x0 + 240, 770, fill=LIGHT, w=7, key=f"bs{i}", off=(0, 0))
        wrect(d, x0 + 70, 705, x0 + 170, 750, fill=WHITE, w=4, key=f"bsd{i}", off=(0, 0))
        text(d, x0 + 120, 728, lab, 42)
    s.setdefault("w", Wander(70, ANT_S, box=(650, 610, 870, 685), seed=2)).draw(c.img)
    text(d, 300, 840, "you", 64)
    text(d, 760, 840, "your 2.4M ants", 60)
    pop(c, "5 : 1", 760, 300, 200, at=tf, col=RED, face=BRUSH)
    if c.t > tf:
        for i, (x, y) in enumerate(((600, 200), (930, 230), (700, 450))):
            sparkle(d, x, y, 22 + 10 * math.sin(c.t * 7 + i), f"ssp{i}")


def sit(c):
    d, s = c.d, c.state
    wline(d, [(40, 860), (1040, 860)], w=6, key="g")
    xs = (170, 410, 650, 890)
    for i, x in enumerate(xs):
        s.setdefault(f"w{i}", Wander(24, ANT_S, box=(x - 80, 805, x + 80, 850), seed=i)).draw(c.img)
    t0 = q(c, "sits")
    for i, x in enumerate(xs):
        ti = t0 + i * 0.3
        if c.t < ti:
            continue
        k = ease((c.t - ti) / 0.25)
        y = lerp(-200, 760, k)
        if k >= 1:
            c.once(f"j{i}", "thud")
        sq = clamp((c.t - ti - 0.25) / 0.15) * (1 - clamp((c.t - ti - 0.5) / 0.3))
        jeans(d, x, y, sq, 0.45, key=f"j{i}")
    pop(c, "8.2 billion people", 540, 110, 84, at=q(c, "Eight"))
    tg = q(c, "giant")
    if c.t > tg:
        k = ease((c.t - tg) / 0.3)
        y = lerp(-500, 660, k)
        if k >= 1:
            c.once("gj", "boom")
            c.flash("gj")
            if c.t - tg < 1.0:
                dust(d, 540, 840, ease((c.t - tg - 0.3) / 0.7), key="gdust")
        jeans(d, 540, y, 0, 1.6, key="gj")
        st(c, "ONE GIANT SIT", 540, 290, 100, at=tg + 0.3, ang=-5)


def noplan(c):
    d = c.d
    wrect(d, 120, 90, 960, 770, fill=WHITE, w=9, key="wb", off=(0, 0))
    for x in (200, 880):
        wline(d, [(x, 770), (x - 20, 980)], w=8, key=f"wbl{x}")
    text(d, 540, 160, "ANT MASTER PLAN", 80, RED, BRUSH)
    checklist(c, [("take the kitchen", 0.2), ("lights out", 0.5), ("bury kevin", 0.8)], x=170, y=290, gap=125, size=56, mark="tick")
    tn = q(c, "not")
    pop(c, "being sat on: ???", 520, 680, 70, at=tn, col=RED, face=BRUSH)
    big_ant(d, 900, 900, 0.42, crown_on=False, key="pa", smirk=False, sweat=c.t > tn, t=c.t)
    if c.t > tn:
        for i in range(3):
            a = c.t * 3 + i * 2.1
            text(d, 900 + 110 * math.cos(a), 700 + 30 * math.sin(a), "?", 60, RED, BRUSH)


def comments(c):
    d = c.d
    k = ease(c.t / 0.5)
    c.once("card", "whoosh")
    x0 = lerp(-900, 140, k)
    wrect(d, x0, 140, x0 + 800, 360, fill=WHITE, w=8, key="card", off=(0, 0))
    wblob(d, x0 + 80, 250, 40, 40, fill=LIGHT, w=5, key="av", off=(0, 0))
    text(d, x0 + 460, 250, "\"we lose 2-1\"", 80)
    tc = q(c, "checked")
    if c.t > tc:
        wrect(d, 380, 440, 700, 830, fill=LIGHT, w=9, key="calc", off=(0, 0))
        wrect(d, 410, 470, 670, 570, fill=(200, 230, 200), w=5, key="cs", off=(0, 0))
        for i in range(9):
            wrect(d, 420 + (i % 3) * 85, 600 + (i // 3) * 70, 480 + (i % 3) * 85, 650 + (i // 3) * 70, w=4, key=f"cb{i}", off=(0, 0))
        ts = q(c, "Still")
        if c.t > ts:
            text(d, 540, 520, "5 : 1", 70)
            c.once("calc", "ding")
    st(c, "PLEASE SIT", 540, 920, 110, at=q(c, "Please"), ang=-5)


def ksits(c):
    d, s = c.d, c.state
    rays(d, 540, 520, c.t, r0=300, r1=900)
    s.setdefault("w", Wander(110, ANT_S, box=(330, 760, 760, 900), seed=3)).draw(c.img)
    sitter(d, 540, 760, 0.85, mood="smug", key="ks", t=c.t)
    tp = q(c, "proudest")
    if c.t > tp:
        crown(d, 540, 760 - 0.85 * 380, 0.55 * back((c.t - tp) / 0.3), key="kc")
        for i, (x, y) in enumerate(((250, 300), (830, 280), (180, 620), (900, 600))):
            sparkle(d, x, y, 24 + 12 * math.sin(c.t * 7 + i), f"ksp{i}")
    tsu = q(c, "surrender")
    if c.t > tsu:
        for i in range(9):
            ti = tsu + i * 0.08
            if c.t > ti:
                x = 350 + i * 50
                flag(d, x, 880 - (i % 3) * 30, c.t + i, f"wf{i}", h=60 * ease((c.t - ti) / 0.2) + 1, col=WHITE)
        c.once("surr", "ding")


# ------------------------------------------------------------------ step 7
def leave(c):
    d, s = c.d, c.state
    rows = s.setdefault("rows", [Mar(32, ANT, 300 + i * 90, y, gap=46, speed=4, direction=1) for i, y in enumerate((470, 650, 830))])
    for m in rows:
        m.draw(c.img, c.t, extra=suitcases(d))
    ta = q(c, "All")
    counter(c, 540, 120, 20_000_000_000_000_000, at=ta, dur=1.0, size=96)
    pop(c, "ants, leaving", 540, 230, 70, at=ta + 0.4, sfx=None)
    tsu = q(c, "suitcases")
    if c.t > tsu:
        lx = rows[1].x[8]
        z = ease((c.t - tsu) / 0.4)
        c.camera(zoom=1 + 1.2 * z, focus=(lx, 620))
        bubble(d, lx + 40, 560, "bye.", 44, key="byeb")


def where(c):
    d, s = c.d, c.state
    wpoly(d, [(200, 400), (540, 130), (880, 400)], fill=(210, 120, 90), w=9, key="roof")
    wpoly(d, [(290, 380), (540, 190), (790, 380)], fill=(250, 240, 220), w=6, key="attic", off=(0, 0))
    wrect(d, 240, 400, 840, 980, fill=(250, 235, 200), w=9, key="walls")
    s.setdefault("w", Wander(30, ANT_S, box=(420, 290, 660, 370), seed=6)).draw(c.img)
    StickPerson(540, 620, 0.55, "kevin").draw(d, mood="worried", t=c.t)
    pop(c, "?", 940, 220, 160, at=0.2, col=RED, face=BRUSH)
    tk = q(c, "Kevin's")
    pop(c, "kevin's attic", 190, 120, 54, at=tk, col=RED)
    if c.t > tk:
        arrow(d, 260, 160, 420, 300, key="att")


def recap(c):
    d, s = c.d, c.state
    wrect(d, 300, 60, 780, 280, fill=(60, 60, 65), w=8, key="film", off=(0, 0))
    for i in range(8):
        d.rectangle([320 + i * 58, 72, 340 + i * 58, 90], fill=WHITE)
        d.rectangle([320 + i * 58, 250, 340 + i * 58, 268], fill=WHITE)
    if c.t < q(c, "Now"):
        text(d, 540, 170, "the end", 90, WHITE, BRUSH)
    checklist(c, [("dig the soil", q(c, "digs")), ("spread the seeds", q(c, "spreads")),
                  ("clean the forest floor", q(c, "cleans"))], x=140, y=420, gap=150, size=70)
    m = s.setdefault("m", Mar(14, ANT, 200, 950, gap=50, speed=3, direction=1))
    m.draw(c.img, c.t, extra=suitcases(d))
    st(c, "NOT THE END", 560, 180, 110, at=q(c, "Now"), ang=-8)


def seeds(c):
    d = c.d
    cols = (PINK, PURPLE, YEL, ORANGE, SKY)
    tw = q(c, "twenty")
    for i in range(20):
        r, j = divmod(i, 5)
        x, y = 160 + j * 190, 360 + r * 125
        ti = 0.1 + i * 0.05
        if c.t < ti:
            continue
        p = back((c.t - ti) / 0.3)
        flower(d, x, y + 80, 0.6 * p, cols[i % 5] if (c.t < tw or i == 12) else LIGHT, key=f"f{i}", sway=6 * math.sin(c.t * 3 + i))
    counter(c, 540, 110, 11_000, at=q(c, "eleven"), dur=1.0, size=130, fmt="{:,}+", face=BRUSH, col=RED)
    pop(c, "kinds of plants", 540, 220, 64, at=q(c, "eleven") + 0.4, sfx=None)
    if c.t > tw:
        p = back((c.t - tw) / 0.3)
        wblob(d, 540, 630, 95 * p, 120 * p, w=8, col=RED, key="hi", off=(0, 0))
        put(c.img, ANT, 605, 690, -1, 0)
        pop(c, "1 in 20 flowering plants", 540, 970, 70, at=tw, col=RED, face=BRUSH)


SNACK_IN = Route([(620, 545), (520, 600), (420, 680), (320, 790)])
SNACK_OUT = Route([(320, 790), (480, 770), (620, 800), (780, 860)])


def snack(c):
    d = c.d
    wrect(d, 40, 560, 1040, 1000, fill=(170, 120, 80), w=0, key="soil", off=(0, 0))
    wline(d, [(40, 560), (1040, 560)], w=8, col=(60, 140, 50), key="grass")
    wblob(d, 300, 800, 200, 100, fill=(220, 185, 140), w=7, key="nest", off=(0, 0))
    wblob(d, 790, 870, 170, 85, fill=(120, 80, 45), w=7, key="trash", off=(0, 0))
    wline(d, SNACK_IN.upto(0.05, 0.95), w=40, col=(220, 185, 140), key="tun1", amp=0)
    wline(d, SNACK_OUT.upto(0.05, 0.95), w=40, col=(220, 185, 140), key="tun2", amp=0)
    text(d, 300, 945, "nest", 44)
    text(d, 790, 975, "trash pile", 44)
    tsn, tc, te, tdu, tg = q(c, "snack"), q(c, "carries"), q(c, "eats"), q(c, "dumps"), q(c, "great")
    snack_left = 1 - clamp((c.t - te - 0.3) / 1.2)
    if c.t < tc:
        sx, sy = 560, 520
        ax = lerp(1000, 640, ease(c.t / max(0.5, tc)))
        put(c.img, ANT_B, ax, 535, -1, 0)
    elif c.t < te:
        u = ease((c.t - tc) / max(0.5, te - tc))
        sx, sy, dx, dy = SNACK_IN.at(u)
        put(c.img, ANT_B, sx, sy, dx, dy)
        sy -= 30
    elif c.t < tdu:
        sx, sy = 300, 770
        put(c.img, ANT_B, 360, 800, -1, 0)
        if snack_left < 1:
            pop(c, "nom", 420, 700, 60, at=te + 0.3)
    else:
        u = ease((c.t - tdu) / max(0.5, (tg - tdu) * 0.8))
        sx, sy, dx, dy = SNACK_OUT.at(u)
        put(c.img, ANT_B, sx, sy, dx, dy)
        sy -= 30
        if u >= 1:
            sy = 830
    wblob(d, sx, sy, 34, 24, fill=BROWN, w=6, key="seed")
    if snack_left > 0.05:
        wblob(d, sx + 34, sy - 6, 16 * snack_left, 14 * snack_left, fill=(250, 235, 150), w=4, key="snk", off=(0, 0))
    if c.t > tsn and c.t < tc + 0.5:
        pop(c, "snack", 760, 380, 70, at=tsn, col=RED, face=BRUSH)
        arrow(d, 720, 420, sx + 50, sy - 20, key="sna")
    if c.t > tg:
        h = 330 * ease((c.t - tg) / 1.0)
        wline(d, [(780, 830), (790, 830 - h)], w=8, col=GREEN, key="sprout")
        if h > 300:
            wblob(d, 830, 520, 40, 18, fill=GREEN, w=5, key="lf1")
            wblob(d, 750, 540, 40, 18, fill=GREEN, w=5, key="lf2")
        st(c, "GREAT SOIL", 540, 150, 110, at=tg + 0.3, ang=-5)


def stuck(c):
    d = c.d
    wline(d, [(40, 860), (1040, 860)], w=7, key="g")
    flower(d, 540, 860, 2.6, PINK, key="big", sway=10 * math.sin(c.t * 1.5))
    n = int(c.t / 0.35)
    for i in range(n):
        age = c.t - i * 0.35
        y = min(830 - (i // 6) * 18, 560 + 1600 * age * age)
        x = 540 + ((i * 37) % 120 - 60)
        wblob(d, x, y, 14, 10, fill=BROWN, w=4, key=f"sd{i}", off=(0, 0))
    st(c, "NO DELIVERY", 540, 140, 110, at=q(c, "delivery"), ang=-6)
    ty = q(c, "Year")
    if c.t > ty:
        p = back((c.t - ty) / 0.3)
        wrect(d, 830, 300, 830 + 160 * p, 300 + 170 * p, fill=WHITE, w=7, key="cal", off=(0, 0))
        d.rectangle([836, 306, 824 + 160 * p, 340], fill=RED)
        if p > 0.8:
            text(d, 910, 410, "year 1", 48)
        pop(c, "looks fine", 230, 400, 64, at=ty + 0.3)
    tsc = q(c, "scary")
    if c.t > tsc:
        c.camera(zoom=1 + 0.35 * ease((c.t - tsc) / 1.0), focus=(540, 760))
        st(c, "SCARY PART", 540, 960, 70, at=tsc, ang=4)


def kpier(c):
    d = c.d
    for i in range(4):
        waves(d, 680 + i * 80, c.t + i * 0.6, f"pw{i}", amp=9)
    wrect(d, -20, 580, 560, 620, fill=(170, 120, 70), w=8, key="pier")
    for x in range(40, 560, 110):
        wline(d, [(x, 620), (x, 760)], w=12, key=f"post{x}")
    tend = q(c, "end")
    bx = lerp(260, 680, ease(c.t / max(0.5, tend)))
    bob = 8 * math.sin(c.t * 3)
    StickPerson(bx, 520 + bob, 0.38, "kevin").draw(d, mood="happy", arms="wave", t=c.t)
    boat(d, bx, 690 + bob, 0.7, key="kb", sail=False)
    wline(d, [(960, 560), (960, 420)], w=8, key="sgp")
    wrect(d, 870, 330, 1030, 420, fill=WHITE, w=6, key="sg", off=(0, 0))
    text(d, 950, 375, "south →", 44)
    st(c, "PROGRESS: 1 PIER", 540, 170, 100, at=tend, ang=-5)


# ------------------------------------------------------------------ step 8
def clean(c):
    d = c.d
    wline(d, [(40, 860), (1040, 860)], w=7, key="g")
    sweep = 30 * math.sin(c.t * 6)
    big_ant(d, 330, 690, 0.6, crown_on=False, key="ja")
    wline(d, [(400, 560), (520 + sweep, 840)], w=10, col=BROWN, key="broom")
    wpoly(d, [(490 + sweep, 830), (560 + sweep, 830), (580 + sweep, 870), (470 + sweep, 870)], fill=YEL, w=6, key="bristle")
    for i in range(8):
        x = 600 + i * 55 + (c.t * 60 * (1 + i % 3)) % 400
        if x < 1020:
            wblob(d, x, 845 - (i % 2) * 10, 22, 10, fill=(190, 140, 60) if i % 2 else (120, 160, 60), w=4, key=f"lf{i}")
    wrect(d, 640, 300, 980, 520, fill=(255, 240, 245), w=8, key="card", off=(0, 0))
    text(d, 810, 410, "thank you!", 70, (200, 60, 120))
    tt = q(c, "thanked")
    if c.t > tt:
        p = ease((c.t - tt) / 0.3)
        wline(d, [(620, 290), (620 + 380 * p, 290 + 250 * p)], w=12, col=RED, key="cx1")
        wline(d, [(1000, 290), (1000 - 380 * p, 290 + 250 * p)], w=12, col=RED, key="cx2")
        c.once("cx", "bonk")
    st(c, "CLEANING", 540, 140, 120, at=q(c, "Cleaning"), ang=-5)


def borneo(c):
    d = c.d
    cx, cy, r = 540, 470, 260
    ta = q(c, "ants")
    f = 0.5 * ease((c.t - ta) / 1.2)
    wblob(d, cx, cy, r, r, fill=LIGHT, w=0, key="pbg", off=(0, 0))
    if f > 0.01:
        d.pieslice([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * f, fill=(150, 90, 50))
    wblob(d, cx, cy, r, r, w=9, key="pie", off=(0, 0))
    if f > 0.01:
        a = math.radians(-90 + 360 * f)
        wline(d, [(cx, cy - r), (cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))], w=7, key="pl")
    for i in range(12):
        a = c.t * 0.8 + i * 2 * math.pi / 12
        put(c.img, ANT, cx + (r + 40) * math.cos(a), cy + (r + 40) * math.sin(a), -math.sin(a), math.cos(a))
    pop(c, "borneo rainforest study", 540, 90, 62, at=q(c, "Borneo"))
    if f > 0.45:
        text(d, cx + 120, cy, "ants", 70, WHITE, BRUSH)
        text(d, cx - 120, cy, "others", 60, GREY)
    pop(c, "ants: about half the cleanup", 540, 810, 70, at=ta + 1.0, col=RED, face=BRUSH)
    tg = q(c, "gone")
    for i, (w_, x) in enumerate((("Dead", 250), ("fallen", 540), ("dropped", 830))):
        ti = q(c, w_)
        if c.t < ti:
            continue
        p = back((c.t - ti) / 0.3)
        xx = x + max(0.0, c.t - tg) * 600
        if xx > 1150:
            continue
        c.once(f"it{i}", "pop")
        if i == 0:
            put(c.img, BEETLE, xx, 930, 0, 1)
            wline(d, [(xx - 12, 900), (xx + 12, 915)], w=4, key="bx")
        elif i == 1:
            wblob(d, xx, 930, 34 * p, 32 * p, fill=RED, w=5, key="fruit")
            wline(d, [(xx, 900), (xx + 6, 880)], w=5, col=BROWN, key="fst")
        else:
            wblob(d, xx, 930, 26 * p, 18 * p, fill=BROWN, w=5, key="sd")
        if c.t > tg:
            put(c.img, ANT, xx + 40, 955, 1, 0)


def piles(c):
    d = c.d
    wline(d, [(40, 900), (1040, 900)], w=7, key="g")
    td, to, ts, tk = q(c, "Dead"), q(c, "Old"), q(c, "sandwich"), q(c, "Kevin's")
    items = [("b", 300 + i * 90, td + i * 0.18, 880 - (i % 2) * 40) for i in range(6)]
    items += [("f", 360 + i * 85, to + i * 0.2, 800 - (i % 2) * 40) for i in range(5)]
    for i, (kind, x, t0, rest) in enumerate(items):
        if c.t < t0:
            continue
        y = min(rest, -80 + 0.5 * 4000 * (c.t - t0) ** 2)
        if y >= rest and i % 3 == 0:
            c.once(f"land{i}", "bonk")
        if kind == "b":
            wblob(d, x, y, 42, 30, fill=(90, 60, 170), w=6, key=f"bt{i}")
            for j in range(3):
                wline(d, [(x - 20 + j * 20, y - 25), (x - 26 + j * 20, y - 55)], w=5, key=f"btl{i}{j}")
            wline(d, [(x - 8, y - 4), (x + 8, y + 8)], w=4, col=WHITE, key=f"bx{i}")
        else:
            wblob(d, x, y, 40, 38, fill=(200, 90, 40), w=6, key=f"fr{i}")
            wblob(d, x - 10, y + 6, 10, 8, fill=(110, 70, 30), w=0, key=f"frs{i}", off=(0, 0))
    if c.t > ts:
        y = min(660, -150 + 0.5 * 4000 * (c.t - ts) ** 2)
        if y >= 660:
            c.once("sland", "splat")
            for i in range(5):
                a = c.t * 4 + i * 1.3
                d.ellipse([600 + 140 * math.cos(a) - 5, 560 + 50 * math.sin(a * 1.3) - 5, 600 + 140 * math.cos(a) + 5, 560 + 50 * math.sin(a * 1.3) + 5], fill=INK)
            for i in range(3):
                wline(d, [(480 + i * 120, 520), (500 + i * 120, 480), (480 + i * 120, 440)], w=5, col=GREEN, key=f"stink{i}")
        sandwich(d, 600, y, 150, key="old", old=True)
    pop(c, "dead beetles, old fruit", 540, 110, 70, at=td)
    if c.t > tk:
        pop(c, "kevin's", 880, 400, 64, at=tk, col=RED)
        arrow(d, 860, 440, 760, 560, key="ka")
    st(c, "NOBODY WANTS IT", 540, 250, 100, at=q(c, "Nobody"), ang=-5, sfx="pop")


TUNNELS = [Route([(200, 300), (220, 450), (160, 600), (230, 760)]), Route([(470, 300), (440, 480), (560, 620), (520, 880)]),
           Route([(760, 300), (800, 420), (700, 560), (780, 720), (900, 800)]), Route([(560, 620), (680, 600)])]


def dig(c):
    d = c.d
    wrect(d, 40, 300, 1040, 1000, fill=(170, 120, 80), w=0, key="soil", off=(0, 0))
    wrect(d, 40, 270, 1040, 300, fill=(80, 170, 70), w=0, key="grass", off=(0, 0))
    tn = q(c, "Now")
    g = ease(c.t / max(1.0, tn - 0.5))
    for i, R in enumerate(TUNNELS):
        u = g
        pts = R.upto(0, max(0.02, u), 40)
        wline(d, pts, w=46, col=INK, key=f"tn{i}", amp=0)
        wline(d, pts, w=34, col=(235, 205, 165), key=f"tn{i}", amp=0)
        if c.t < tn:
            x, y, dx, dy = R.at(u)
            put(c.img, ANT, x, y, dx, dy)
            if i < 3:
                for j in range(3):
                    x2, y2, dx2, dy2 = R.at((u * 0.9 - 0.15 * j - c.t * 0.1) % max(0.05, u))
                    put(c.img, ANT_S, x2, y2, dx2, dy2)
    pop(c, "every continent but one", 540, 110, 70, at=q(c, "every"))
    if c.t > tn:
        c.once("gone", "whoosh")
        for i in range(3):
            ti = tn + 0.6 + i * 0.5
            if c.t > ti:
                text(d, 540 + i * 90, 700 + i * 60, "hello?" if i == 0 else "hello..", 52 - i * 6, (120, 80, 50))
    st(c, "EMPTY", 540, 470, 130, at=q(c, "empty"), ang=-6)


def dirt(c):
    d, s = c.d, c.state
    wrect(d, 40, 330, 1040, 1000, fill=(205, 165, 115), w=0, key="dirt", off=(0, 0))
    wline(d, [(40, 330), (1040, 330)], w=7, key="g")
    counter(c, 540, 120, 20_000_000_000_000_000, at=0.1, dur=1.0, size=96)
    pop(c, "tiny shovels", 540, 230, 70, at=0.8, sfx=None)
    tsm = q(c, "same")
    for i in range(32):
        r, j = divmod(i, 8)
        x, y = 130 + j * 118, 410 + r * 105
        if c.t < tsm:
            put(c.img, SHOVEL, x, y - 12 * abs(math.sin(c.t * 7 + i)), 0.15 * math.sin(c.t * 7 + i), -1)
        else:
            put(c.img, SHOVEL, x, y + 30, 1 if i % 2 else -1, 0.25 * ((i % 3) - 1))
    if c.t > tsm:
        c.once("drop", "crash")
        if c.t - tsm < 0.8:
            dust(d, 540, 640, ease((c.t - tsm) / 0.8), key="dd")
    st(c, "NOBODY PICKS THEM UP", 540, 880, 80, at=q(c, "Nobody"), ang=-4)


def rain(c):
    d = c.d
    for i, (x0, x1) in enumerate(((60, 520), (560, 1020))):
        wrect(d, x0, 420, x1, 980, fill=(170, 120, 80) if i == 0 else (150, 110, 80), w=7, key=f"sp{i}")
        wblob(d, (x0 + x1) / 2, 200, 170, 60, fill=(200, 205, 215), w=6, key=f"cl{i}")
    for j, (a, b) in enumerate((((140, 420), (170, 900)), ((300, 420), (260, 820)), ((430, 420), (460, 940)))):
        wline(d, [a, ((a[0] + b[0]) / 2 + 25, (a[1] + b[1]) / 2), b], w=26, col=(225, 195, 155), key=f"rt{j}", amp=0)
    wline(d, [(560, 420), (1020, 420)], w=14, col=(90, 70, 50), key="crust")
    text(d, 290, 110, "with tunnels", 54)
    text(d, 790, 110, "no tunnels", 54, RED)
    for i in range(90):
        t0 = i * 0.07
        age = c.t - t0
        if age < 0:
            continue
        side = i % 2
        x = (90 + (i * 53) % 400) + side * 500
        y = 250 + age * 600
        if y < 412:
            wline(d, [(x, y), (x - 4, y + 22)], w=5, col=BLUE, key=f"dr{i}", amp=0)
        elif side == 0:
            yy = 420 + (age - 0.27) * 220
            if yy < 940:
                wblob(d, x, yy, 7, 9, fill=BLUE, w=0, key=f"dp{i}", off=(0, 0))
        else:
            xx = x + (age - 0.27) * 500
            if xx < 1060:
                wblob(d, xx, 405, 9, 6, fill=BLUE, w=0, key=f"dp{i}", off=(0, 0))
    tr = q(c, "rain")
    pop(c, "soaks in", 290, 360, 60, at=tr, col=BLUE, face=BRUSH)
    if c.t > q(c, "runs"):
        arrow(d, 700, 370, 1000, 370, col=BLUE, key="ro")
    st(c, "RUNS OFF", 790, 700, 100, at=q(c, "runs"), ang=-6)


def fade(c):
    d = c.d
    wline(d, [(40, 900), (1040, 900)], w=7, key="g")
    g = np.random.default_rng(8)
    cols = (PINK, PURPLE, YEL, ORANGE, SKY, RED)
    for i in range(18):
        x, y = g.uniform(90, 990), g.uniform(560, 900)
        tf = 0.6 + g.uniform(0, c.T - 1.6)
        f = clamp((c.t - tf) / 0.8)
        col = tuple(int(lerp(a, 190, f)) for a in cols[i % 6])
        flower(d, x, y, 0.8, col, key=f"ff{i}", sway=5 * math.sin(c.t * 2 + i) * (1 - f), droop=f)
    wblob(d, 880, 200, 90, 90, fill=WHITE, w=8, key="clk", off=(0, 0))
    a = c.t * 8
    wline(d, [(880, 200), (880 + 70 * math.cos(a), 200 + 70 * math.sin(a))], w=7, col=RED, key="ch")
    wline(d, [(880, 200), (880 + 45 * math.cos(a / 12), 200 + 45 * math.sin(a / 12))], w=9, key="ch2")
    pop(c, "decades pass...", 380, 180, 80, at=0.3)
    pop(c, "fading", 380, 320, 120, at=q(c, "fading"), col=GREY, face=BRUSH)


def kwave(c):
    d = c.d
    for i in range(4):
        waves(d, 690 + i * 80, c.t + i * 0.6, f"ww{i}", amp=9)
    for i, t0 in enumerate((0.2, 2.0, 3.8)):
        x = -250 + (c.t - t0) * 520
        if -260 < x < 1340:
            boat(d, x, 870, 0.75, key=f"pb{i}")
    wrect(d, -20, 580, 420, 620, fill=(170, 120, 70), w=8, key="pier")
    for x in range(40, 420, 110):
        wline(d, [(x, 620), (x, 760)], w=12, key=f"post{x}")
    bob = 8 * math.sin(c.t * 3)
    StickPerson(530, 480 + bob, 0.42, "kevin").draw(d, mood="worried" if c.t > q(c, "None") else "happy", arms="wave", t=c.t * 2)
    boat(d, 530, 670 + bob, 0.7, key="kb", sail=False)
    if c.t > q(c, "waves"):
        bubble(d, 760, 330, "hey!", 60, key="hey")
    st(c, "NONE STOP", 540, 140, 110, at=q(c, "None"), ang=-5, sfx="pop")


# ------------------------------------------------------------------ step 9
def security(c):
    d = c.d
    a = 0.4 * math.sin(c.t * 1.5)
    beam = [(640, 500), (640 + 500 * math.cos(a - 0.2), 500 + 500 * math.sin(a - 0.2) * 0.4 + 200),
            (640 + 500 * math.cos(a + 0.2), 500 + 500 * math.sin(a + 0.2) * 0.4 + 300)]
    d.polygon(beam, fill=(255, 245, 180))
    for i, x in enumerate((140, 940)):
        wblob(d, x, 880, 150, 100, fill=GREEN, w=8, key=f"bush{i}")
    tn = q(c, "notice")
    if c.t > tn:
        pk = 40 * abs(math.sin(c.t * 2))
        put(c.img, CAT, 120, 790 - pk, 1, 0)
        put(c.img, BEETLE, 960, 790 - pk, -1, 0)
        put(c.img, TERMITE, 200, 800 - pk * 0.7, 1, 0)
    big_ant(d, 540, 700, 0.75, crown_on=False, key="sec", smirk=False)
    wpoly(d, [(440, 450), (640, 450), (680, 490), (400, 490)], fill=BLUE, w=6, key="cap")
    wblob(d, 540, 435, 75, 40, fill=BLUE, w=6, key="capt")
    sparkle(d, 540, 420, 22, "badge")
    wline(d, [(600, 600), (650, 510)], w=14, col=GREY, key="torch")
    st(c, "SECURITY", 540, 140, 130, at=q(c, "security"), ang=-5)


def hunt(c):
    d, s = c.d, c.state
    ws = [s.setdefault(f"w{i}", Wander(14, sp, box=(80, 300, 1000, 990), speed=(1.5, 3.5), seed=40 + i)) for i, sp in enumerate((CAT, BEETLE, TERMITE))]
    for w in ws:
        w.draw(c.img)
    tg = q(c, "gone")
    if c.t < tg:
        x = 100 + (c.t * 220) % 900
        put(c.img, ANT_B, x, 640 + 60 * math.sin(c.t * 2), 1, 0.3 * math.cos(c.t * 2))
    else:
        if c.t - tg < 0.6:
            dust(d, 540, 640, ease((c.t - tg) / 0.6), key="pf")
        c.once("party", "fanfare")
        for w in ws:
            for (x, y) in w.p:
                wpoly(d, [(x - 12, y - 18), (x + 12, y - 18), (x, y - 50)], fill=PINK, w=3, key="hat", off=(0, 0))
        g = np.random.default_rng(2)
        for i in range(40):
            x = g.uniform(60, 1020)
            y = (g.uniform(0, 900) + (c.t - tg) * 200) % 900 + 60
            d.rectangle([x, y, x + 12, y + 8], fill=(PINK, YEL, SKY, GREEN)[i % 4])
    for i, (w_, x) in enumerate((("Caterpillars", 220), ("beetles", 540), ("termites", 860))):
        pop(c, w_.lower(), x, 110, 60, at=q(c, w_), col=(GREEN, PURPLE, ORANGE)[i], face=BRUSH)
    st(c, "DAY OFF: FOREVER", 540, 240, 100, at=q(c, "Forever"), ang=-4)


def orchard(c):
    d = c.d
    tree(d, 540, 960, 1.1, key="ot", fruit=12)
    wblob(d, 740, 430, 80, 65, fill=(150, 210, 90), w=7, key="nest")
    for i in range(4):
        wline(d, [(680 + i * 30, 380), (700 + i * 30, 480)], w=4, col=(60, 120, 40), key=f"nl{i}")
    for i in range(8):
        a = c.t * 2 + i
        put(c.img, ANT_S, 740 + 75 * math.cos(a), 430 + 60 * math.sin(a), -math.sin(a), math.cos(a))
    tp = q(c, "pests")
    for i in range(3):
        cx = 520 + i * 25
        cy = 960 - min(300, c.t * 60) + i * 50
        if c.t > tp + 0.8 + i * 0.3:
            fall = c.t - tp - 0.8 - i * 0.3
            cy += 1200 * fall * fall
            if cy > 1100:
                continue
            c.once(f"boing{i}", "boing")
            put(c.img, CAT, cx + 60, cy, 0, 1)
        else:
            put(c.img, CAT, cx, cy, 0, -1)
            if c.t > tp:
                u = clamp((c.t - tp) / (0.8 + i * 0.3))
                put(c.img, ANT, lerp(740, cx + 10, u), lerp(470, cy - 20, u), cx - 740, cy - 470)
    pop(c, "southern china", 540, 70, 60, at=q(c, "southern"))
    pop(c, "year 304", 540, 160, 100, at=q(c, "three"), col=RED, face=BRUSH)


def oldest(c):
    d = c.d
    u = ease(c.t / 0.8)
    w = 380 * u
    wrect(d, 540 - w, 110, 540 + w, 580, fill=(245, 230, 190), w=7, key="scr", off=(0, 0))
    for sg in (-1, 1):
        wrect(d, 540 + sg * w - 25, 90, 540 + sg * w + 25, 600, fill=(200, 160, 100), w=7, key=f"rl{sg}", off=(0, 0))
    if u > 0.95:
        text(d, 540, 190, "ant security", 100, RED, BRUSH)
        tree(d, 400, 550, 0.5, key="st", fruit=5)
        wblob(d, 455, 370, 32, 26, fill=(150, 210, 90), w=5, key="sn")
        text(d, 720, 430, "since 304", 60)
    st(c, "OLDEST KNOWN", 560, 690, 64, at=q(c, "oldest"), ang=4)
    wline(d, [(110, 800), (970, 800)], w=8, key="tl")
    text(d, 110, 860, "304", 50)
    text(d, 960, 860, "today", 50)
    tsv = q(c, "seventeen")
    if c.t > tsv:
        x = lerp(110, 960, ease((c.t - tsv) / 1.4))
        wblob(d, x, 800, 20, 20, fill=RED, w=5, key="mk", off=(0, 0))
    counter(c, 540, 950, 1700, at=tsv, dur=1.0, size=80, fmt="{:,}+ years ago")


def pests(c):
    d, s = c.d, c.state
    if "s1" not in s:
        g = np.random.default_rng(5)
        def tg(n):
            a, r = g.uniform(0, 2 * np.pi, n), np.sqrt(g.uniform(0, 1, n))
            return np.column_stack([600 + 200 * r * np.cos(a), 600 + 280 * r * np.sin(a)])
        s["s1"] = Swarm(CAT, tg(70), start=0.3, end=c.T * 0.6, speed=(4, 8), seed=1, edges="right")
        s["s2"] = Swarm(BEETLE, tg(90), start=0.5, end=c.T * 0.6, speed=(5, 9), seed=2)
    wline(d, [(40, 960), (1040, 960)], w=7, key="g")
    wrect(d, 520, 880, 680, 960, fill=(200, 110, 60), w=7, key="pot")
    wline(d, [(600, 880), (600, 360)], w=10, col=GREEN, key="stem")
    for i in range(6):
        y = 420 + i * 75
        sg = 1 if i % 2 else -1
        wblob(d, 600 + sg * 90, y, 80, 28, fill=GREEN, w=5, key=f"lf{i}")
    frac = (s["s1"].arrived_frac() + s["s2"].arrived_frac()) / 2
    for i in range(8):
        if frac < (i + 1) / 9:
            wblob(d, 600 + (110 if i % 2 else -110), 450 + i * 52, 30, 28, fill=RED, w=5, key=f"tm{i}")
    s["s1"].draw(c.img, c.t)
    s["s2"].draw(c.img, c.t)
    StickPerson(170, 520, 0.6, "kevin").draw(d, mood="panic" if frac > 0.4 else "worried", t=c.t)
    text(d, 540, 90, f"visitors: {s['s1'].arrived_count() + s['s2'].arrived_count()}", 72)
    st(c, "FULLY BOOKED", 760, 220, 90, at=q(c, "visitors"), ang=7)


def terms(c):
    d, s = c.d, c.state
    wrect(d, 130, 80, 950, 990, fill=(252, 247, 228), w=9, key="paper", off=(0, 0))
    text(d, 540, 170, "PEACE TREATY", 100, RED, BRUSH)
    text(d, 540, 255, "ants & humans", 54)
    checklist(c, [("kitchen: theirs", q(c, "One")), ("picnics: theirs", q(c, "Two")),
                  ("nobody sits on anybody", q(c, "Three", 1))], x=170, y=400, gap=170, size=60, mark="tick")
    st(c, "EVER AGAIN", 640, 900, 90, at=q(c, "again"), ang=-8)
    big_ant(d, 900, 940, 0.3, crown_on=False, key="law")


def sign(c):
    d, s = c.d, c.state
    ts, te, tc = q(c, "signs"), q(c, "everyone"), q(c, "carried")
    wrect(d, 420, 120, 980, 860, fill=(252, 247, 228), w=9, key="paper", off=(0, 0))
    text(d, 700, 200, "PEACE TREATY", 76, RED, BRUSH)
    for i in range(5):
        wline(d, [(480, 300 + i * 60), (920, 300 + i * 60)], w=4, col=LIGHT, key=f"ln{i}")
    wline(d, [(480, 720), (920, 720)], w=5, key="sl")
    StickPerson(200, 420, 0.62, "kevin").draw(d, mood="panic" if c.t > tc + 0.3 else "smug", arms="point", t=c.t)
    g = clamp((c.t - ts) / 1.0)
    if c.t > ts:
        c.once("scrib", "scribble")
        n = int(4 + 36 * g)
        pts = [(500 + i * 10, 700 + 22 * math.sin(i * 1.7) - (i % 3) * 6) for i in range(n)]
        wline(d, pts, w=6, col=BLUE, key="sig", amp=1)
        px, py = pts[-1]
    else:
        px, py = 500, 700
    if c.t > tc:
        k = ease((c.t - tc) / 0.3)
        px = lerp(px, 600, k) + max(0.0, c.t - tc - 0.3) * 420
        py = lerp(py, 940, k)
        for i in range(5):
            put(c.img, ANT, px - 60 + i * 40, 965, 1, 0)
    wline(d, [(px, py), (px + 30, py - 110)], w=14, col=INK, key="pen")
    wline(d, [(px + 4, py - 14), (px + 28, py - 104)], w=8, col=BLUE, key="pen", amp=0)
    st(c, "SIGNED", 760, 520, 120, at=te, ang=10)


# ------------------------------------------------------------------ step 10
def million(c):
    d, s = c.d, c.state
    counter(c, 540, 140, 1_000_000, at=0.1, dur=1.0, size=150, face=BRUSH, col=RED)
    pop(c, "years later", 540, 260, 74, at=1.0, sfx=None)
    flip = int(c.t / 1.5) % 2
    u = (c.t % 1.5) / 1.5
    cx, cy = 540, 560
    wline(d, [(cx - 130, cy - 210), (cx + 130, cy - 210)], w=14, col=BROWN, key="ht")
    wline(d, [(cx - 130, cy + 210), (cx + 130, cy + 210)], w=14, col=BROWN, key="hb")
    wline(d, [(cx - 100, cy - 200), (cx - 10, cy), (cx - 100, cy + 200)], w=8, key="hl")
    wline(d, [(cx + 100, cy - 200), (cx + 10, cy), (cx + 100, cy + 200)], w=8, key="hr")
    top = 1 - u
    wpoly(d, [(cx - 80 * top, cy - 10 - 170 * top), (cx + 80 * top, cy - 10 - 170 * top), (cx, cy - 10)], fill=GOLD, w=0, key="st", off=(0, 0))
    wpoly(d, [(cx - 85 * u, cy + 200), (cx + 85 * u, cy + 200), (cx, cy + 200 - 160 * u)], fill=GOLD, w=0, key="sb", off=(0, 0))
    d.line([(cx, cy), (cx, cy + 200)], fill=GOLD, width=4)
    m = s.setdefault("m", Mar(10, ANT, 140, 920, gap=70, speed=0.8, direction=1))
    m.draw(c.img, c.t)
    st(c, "NO RUSH", 820, 700, 100, at=q(c, "hurry"), ang=8)


def dinos(c):
    d, s = c.d, c.state
    wline(d, [(40, 900), (1040, 900)], w=7, key="g")
    x = 480 + c.t * 15
    dino(d, x, 610, 0.95, t=c.t)
    m = s.setdefault("m", Mar(16, ANT, 300, 885, gap=44, speed=2.4, direction=1))
    m.draw(c.img, c.t)
    th = q(c, "hundred")
    counter(c, 540, 110, 100_000_000, at=th, dur=1.0, size=110, fmt="{:,}+ years", face=BRUSH, col=RED)
    pop(c, "ants + dinosaurs", 540, 220, 64, at=q(c, "dinosaurs"))


def asteroid(c):
    d, s = c.d, c.state
    th = q(c, "hit")
    wline(d, [(40, 900), (1040, 900)], w=7, key="g")
    m = s.setdefault("m", Mar(18, ANT, 400, 885, gap=44, speed=3, direction=1))
    gone = c.t > th + 0.5
    if not gone:
        dino(d, 640, 620, 0.75, t=c.t, dazed=c.t > th)
    else:
        wblob(d, 680, 900, 260, 40, fill=(120, 90, 60), w=7, key="crater", off=(0, 0))
        if c.t - th < 1.2:
            dust(d, 680, 820, ease((c.t - th - 0.5) / 0.7), key="pf")
    if c.t < th:
        u = clamp(c.t / max(0.4, th)) ** 2
        ax, ay = lerp(-120, 680, u), lerp(-120, 620, u)
        speedlines(d, ax, ay, 90, 260, 18, "asl")
        wblob(d, ax - 70, ay - 70, 70, 50, fill=ORANGE, w=0, key="fl", off=(0, 0))
        wblob(d, ax, ay, 75, 70, fill=(130, 110, 100), w=9, key="ast")
    boom_t(c, 680, 620, 330, at=th)
    if 0 < c.t - th < 0.4:
        c.camera(zoom=1.15, focus=(680, 620))
    m.draw(c.img, c.t)
    st(c, "STILL HERE", 540, 200, 120, at=q(c, "Still"), ang=-5)


BRIDGE = [(400 + 280 * u, 520 + 80 * math.sin(math.pi * u)) for u in np.linspace(0, 1, 11)]


def bridges(c):
    d = c.d
    wpoly(d, [(-20, 520), (400, 520), (420, 1060), (-20, 1060)], fill=(180, 150, 110), w=8, key="cl1")
    wpoly(d, [(680, 520), (1100, 520), (1100, 1060), (660, 1060)], fill=(180, 150, 110), w=8, key="cl2")
    waves(d, 960, c.t, "riv", x0=420, x1=660, col=BLUE)
    tf, tb = q(c, "fungus"), q(c, "bridges")
    if c.t > tf:
        for i, x in enumerate((110, 230, 330)):
            p = back((c.t - tf - i * 0.15) / 0.3)
            if p > 0.05:
                wline(d, [(x, 520), (x, 520 - 50 * p)], w=12, col=(240, 230, 210), key=f"ms{i}")
                wblob(d, x, 520 - 60 * p, 50 * p, 30 * p, fill=(240, 230, 210), w=6, key=f"mc{i}")
        for i in range(3):
            put(c.img, ANT_S, 160 + i * 90 + 10 * math.sin(c.t * 4 + i), 505, 1 if i % 2 else -1, 0)
        pop(c, "fungus farm", 220, 360, 60, at=tf, col=(120, 90, 40))
    if c.t > tb:
        n = min(len(BRIDGE), int((c.t - tb) / 0.08))
        for i in range(n):
            x, y = BRIDGE[i]
            put(c.img, ANT, x, y, 1, 0.3 * math.sin(i))
        if n == len(BRIDGE):
            R = Route([(380, 500)] + [(x, y - 24) for x, y in BRIDGE] + [(700, 500)])
            for j in range(6):
                uu = ((c.t - tb - 1.0) * 0.35 + j / 6) % 1
                x, y, dx, dy = R.at(uu)
                put(c.img, ANT, x, y, dx, dy)
        pop(c, "living bridge", 760, 360, 84, at=tb, col=RED, face=BRUSH)
    st(c, "A MILLION YEARS? EASY.", 540, 140, 90, at=q(c, "nothing"), ang=-4)


def clock(c):
    d = c.d
    cx, cy, r = 540, 560, 340
    ts, tsh = q(c, "Squeeze"), q(c, "showed")
    wblob(d, cx, cy, r, r, fill=WHITE, w=10, key="face", off=(0, 0))
    for i, lab in enumerate(("12", "3", "6", "9")):
        a = -math.pi / 2 + i * math.pi / 2
        text(d, cx + (r - 60) * math.cos(a), cy + (r - 60) * math.sin(a), lab, 60)
    if c.t < ts:
        pop(c, "humans: ~300,000 years", 540, 110, 70, at=q(c, "three"))
    else:
        if c.t < tsh:
            pop(c, "all of ant history = 1 day", 540, 110, 70, at=ts)
        g = ease((c.t - ts) / max(1.0, tsh - ts - 0.2))
        a = -math.pi / 2 + 2 * math.pi * g
        if g > 0.01:
            d.pieslice([cx - r + 20, cy - r + 20, cx + r - 20, cy + r - 20], -90, -90 + 360 * g, fill=(235, 215, 185))
            c.once("sweep", "ticks", dur=max(1.0, tsh - ts - 0.2))
        wline(d, [(cx, cy), (cx + (r - 30) * math.cos(a), cy + (r - 30) * math.sin(a))], w=12, key="hand")
        if g > 0.3:
            put(c.img, ANT_B, cx + (r - 120) * math.cos(a - 0.3), cy + (r - 120) * math.sin(a - 0.3), -math.sin(a), math.cos(a))
    wblob(d, cx, cy, 20, 20, fill=INK, w=4, key="pin", off=(0, 0))
    if c.t > tsh:
        wline(d, [(cx - 3, cy - r + 4), (cx - 3, cy - r + 60)], w=8, col=RED, key="sl")
        z = ease((c.t - tsh) / 0.6)
        c.camera(zoom=1 + 2.0 * z, focus=(540, lerp(520, 260, z)))
        pop(c, "humans:", 630, 305, 40, at=tsh + 0.4, col=RED)
        pop(c, "< 5 min", 630, 350, 40, at=tsh + 0.6, col=RED, sfx=None)
        arrow(d, 590, 285, 548, 240, w=4, key="ha", head=14)


def lost(c):
    d, s = c.d, c.state
    tb, tw = q(c, "beat"), q(c, "waited")
    scoreboard(d, "HUMANS", "ANTS", "5" if c.t > tb else "?", "1" if c.t > tb else "?", y0=90, y1=470)
    if c.t < tw:
        trophy(d, 320, 720, 1.0, key="lt")
        text(d, 320, 870, "ours!", 60)
    else:
        x = 320 + (c.t - tw) * 300
        trophy(d, x, 700, 1.0, key="lt", ang=0.1 * math.sin(c.t * 8))
        for i in range(6):
            put(c.img, ANT, x - 110 + i * 44, 830, 1, 0)
    st(c, "THEY JUST WAITED", 540, 950, 100, at=tw, ang=-4)


def karrive(c):
    d = c.d
    tm, tmil, tst = q(c, "made"), q(c, "million"), q(c, "steer")
    wpoly(d, [(450, 640), (520, 520), (1100, 500), (1100, 1060), (420, 1060)], fill=(225, 240, 255), w=9, key="ice")
    for i in range(3):
        waves(d, 720 + i * 90, c.t + i, f"kw{i}", x0=-20, x1=440, amp=8)
    penguin(d, 900, 640, 1.0, key="p1", t=c.t)
    penguin(d, 1000, 680, 0.8, key="p2", t=c.t + 1)
    wline(d, [(760, 520), (760, 400)], w=8, key="sp")
    wrect(d, 680, 320, 860, 410, fill=WHITE, w=6, key="sg", off=(0, 0))
    text(d, 770, 365, "0 ants", 54, RED)
    hit = tm + 0.3
    if c.t < hit:
        bx = lerp(-200, 380, ease(c.t / max(0.5, hit)))
        StickPerson(bx, 470, 0.4, "kevin").draw(d, mood="worried", t=c.t)
        head(d, bx, 470, 0.4, "worried", "kh", c.t, beard=True)
        boat(d, bx, 640, 0.75, key="kb", sail=False)
    else:
        boat(d, 360, 660, 0.75, key="kb", sail=False)
        u = ease((c.t - hit) / 0.6)
        kx, ky = lerp(380, 600, u), lerp(470, 330, u) - 120 * math.sin(math.pi * u)
        StickPerson(kx, ky, 0.4, "kevin").draw(d, mood="panic" if u < 1 else "happy", arms="up", t=c.t)
        head(d, kx, ky, 0.4, "panic" if u < 1 else "happy", "kh", c.t, beard=True)
    boom_t(c, 470, 620, 150, at=hit)
    pop(c, "1,000,000 years later", 540, 110, 80, at=tmil, col=RED, face=BRUSH)
    st(c, "STILL CAN'T STEER", 540, 940, 90, at=tst, ang=-4)


def lunch(c):
    d = c.d
    to, t1 = q(c, "opened"), q(c, "one")
    wrect(d, 40, 700, 1040, 1000, fill=(225, 240, 255), w=0, key="ice", off=(0, 0))
    wline(d, [(40, 700), (1040, 700)], w=7, key="g")
    wrect(d, 200, 575, 420, 700, fill=(205, 228, 250), w=7, key="seat", off=(0, 0))   # an ice block to sit on
    sitter(d, 300, 575, 0.75, mood="happy" if c.t < t1 else "worried", key="ls", t=c.t, arms="lap", beard=True)
    bx, by = 650, 640
    wrect(d, bx - 120, by - 60, bx + 120, by + 60, fill=RED, w=8, key="lbox")
    op = ease((c.t - to) / 0.4)
    a = -math.pi / 2 * 0.85 * op
    hx, hy = bx + 120, by - 60
    lid = [(hx, hy), (hx - 240 * math.cos(a), hy + 240 * math.sin(a)), (hx - 240 * math.cos(a) + 30 * math.sin(-a), hy + 240 * math.sin(a) - 30 * math.cos(a)), (hx, hy - 30)]
    if op > 0:
        wrect(d, bx - 105, by - 50, bx + 105, by + 50, fill=(250, 245, 230), w=5, key="inside", off=(0, 0))
        sandwich(d, bx, by + 30, 70, key="ls")
        c.once("lid", "pop")
    wpoly(d, lid, fill=(200, 30, 40), w=7, key="lid")
    if c.t > t1:
        put(c.img, ANT_B, bx + 10 + 6 * math.sin(c.t * 5), by - 30, -1, 0)
        c.once("ant1", "thud")
        z = ease((c.t - t1) / 0.25)
        c.camera(zoom=1 + 1.8 * z, focus=(bx, by - 20))


def kicker(c):
    d, s = c.d, c.state
    tu, tt = q(c, "understood"), q(c, "They")
    if c.t < tt:
        head(d, 300, 520, 2.6, "panic" if c.t > tu else "calm", "kk", c.t)
        def ant(dd):
            draw_ant(dd, 1080 - 800, 560, 320, 0)
            dd.ellipse([1080 - 800 + 105, 520, 1080 - 800 + 130, 545], fill=WHITE)
        layer(c, ant, 1.0, flip_x=True)
        if c.t > tu:
            for i, (x, y) in enumerate(((140, 220), (460, 200))):
                wline(d, [(x, y), (x + 20, y - 60)], w=8, key=f"shk{i}")
        c.camera(zoom=1 + 0.08 * ease(c.t / max(1, tt)), focus=(540, 520))
    else:
        s.setdefault("w", Wander(140, ANT, seed=9)).draw(c.img)
        rays(d, 540, 560, c.t)
        d.rectangle([0, 800, 1080, 1040], fill=WHITE)   # clean band so the last words sit on white
        p = back((c.t - tt) / 0.4)
        if p > 0.05:
            big_ant(d, 540, 600, p * 0.85, key="kba")
        st(c, "JUST LETTING US STAY", 540, 900, 76, at=q(c, "letting"), ang=-4)


def cta(c):
    c.state.setdefault("ants", Wander(110, ANT, seed=9)).draw(c.img)
    wrect(c.d, 110, 150, 970, 850, fill=WHITE, w=10, key="ctabox", off=(0, 0))
    pop(c, "what do we simulate", 540, 280, 90)
    pop(c, "all the way next?", 540, 420, 130, at=0.3, col=RED, face=BRUSH)
    pop(c, "best idea gets made", 540, 580, 80, at=0.8, sfx=None)
    y = 660 + 14 * math.sin(c.t * 8)
    arrow(c.d, 540, y, 540, y + 80, w=10, col=INK, key="cta")


def thumbnail(c):
    """Kevin mid-panic as the swarm pours onto him, the crowned ant king looming beside him. No text."""
    s = c.state
    rays(c.d, 790, 560, c.t, r0=250, r1=900)
    k = s.setdefault("kevin", StickPerson(300, 300, 1.1, "kevin"))
    sw = s.setdefault("swarm", Swarm(ANT, k.targets(900, seed=5, arms="up"), start=0.0, end=1.7, speed=(13, 20), seed=6))
    speedlines(c.d, 300, 520, 330, 620, 30, "thspeed", w=6)
    k.draw(c.d, mood="panic", arms="up", t=0.3)
    sw.draw(c.img, c.t)
    wblob(c.d, 300, 300, 92, 85, fill=WHITE, w=12, key="thhead", off=(0, 0))
    for i, (ex, ey) in enumerate(((270, 280), (330, 274))):
        wblob(c.d, ex, ey, 27, 27, fill=WHITE, w=7, key=f"thE{i}", off=(0, 0))
        c.d.ellipse([ex - 5, ey - 5, ex + 5, ey + 5], fill=INK)
    wblob(c.d, 300, 345, 19, 23, fill=INK, w=6, key="thM", off=(0, 0))
    big_ant(c.d, 800, 740, 1.0, key="tba")


SCENES = {
    "cold": cold, "question": question, "trailer": trailer, "promise": promise,
    "decl": decl, "count": count, "each": each, "antarctica": antarctica, "kplan": kplan,
    "kitchen": kitchen, "trail": trail, "louder": louder, "lift": lift, "elephant": elephant_scene, "sandwich": sandwich_scene,
    "lights": lights, "zap": zap, "alarm": alarm, "traffic": traffic, "cost": cost, "airport": airport,
    "day": day, "run": run, "runkm": runkm, "sim": sim, "buried": buried, "driver": driver, "dracula": dracula, "hold": hold,
    "week": week, "team": team, "super": super_, "global": global_, "tp": tp, "kboat": kboat,
    "month": month, "weigh": weigh, "share": share, "sit": sit, "noplan": noplan, "comments": comments, "ksits": ksits,
    "leave": leave, "where": where, "recap": recap, "seeds": seeds, "snack": snack, "stuck": stuck, "kpier": kpier,
    "clean": clean, "borneo": borneo, "piles": piles, "dig": dig, "dirt": dirt, "rain": rain, "fade": fade, "kwave": kwave,
    "security": security, "hunt": hunt, "orchard": orchard, "oldest": oldest, "pests": pests, "beg": beg, "terms": terms, "sign": sign,
    "million": million, "dinos": dinos, "asteroid": asteroid, "bridges": bridges, "clock": clock, "lost": lost,
    "karrive": karrive, "lunch": lunch, "kicker": kicker, "cta": cta,
}
