"""ep005: What if every chicken on Earth crossed the road at the same time?

Set pieces: a curb-line of chickens bolting across a road, a pile of falling chickens under a rolling counter,
a road-wrapped globe that zooms into an evenly spaced chicken line, Kevin's car buried by a real flock sim,
a speedometer + stopwatch chicken sprint, an endless grid of roads that ends on a chicken traffic report,
a T. rex bone match and a dinosaur-shadow migration, and a globe orbited by a ring road full of chickens.
"""
from engine.kit import *

ROAD = (178, 178, 178)
PAPER = (246, 234, 204)
GLASS = (205, 232, 255)
BONE = (246, 238, 215)


# ------------------------------------------------------------------ the chicken
def chicken(d, cx, cy, L, var=0, flip=False, key="ck", beak=0.0):
    """A doodle chicken about L px long, facing right (flip=True faces left)."""
    sg = -1 if flip else 1
    X = lambda u: cx + sg * u * L
    Y = lambda v: cy + v * L
    w = max(2, int(L * 0.045))
    o = (sg * L * 0.03, L * 0.025)
    for i, u in enumerate((-0.08, 0.08)):
        d.line([(X(u), Y(0.2)), (X(u - 0.02), Y(0.44))], fill=ORANGE, width=w + 1)
        d.line([(X(u - 0.1), Y(0.45)), (X(u + 0.08), Y(0.45))], fill=ORANGE, width=w)
    tail = [(X(-0.26), Y(-0.06)), (X(-0.5), Y(-0.36)), (X(-0.44), Y(-0.08)), (X(-0.52), Y(-0.16)), (X(-0.34), Y(0.12))]
    wpoly(d, tail, fill=WHITE, w=w, key=f"{key}t{var}", off=o)
    wblob(d, X(-0.02), Y(0.02), L * 0.34, L * 0.25, fill=WHITE, w=w, key=f"{key}b{var}", off=o)
    d.arc([min(X(-0.18), X(0.12)), Y(-0.06), max(X(-0.18), X(0.12)), Y(0.16)], 0 if not flip else 0, 180, fill=INK, width=max(2, w - 1))
    wblob(d, X(0.29), Y(-0.24), L * 0.14, L * 0.14, fill=WHITE, w=w, key=f"{key}h{var}", off=o)
    for j, (u, v) in enumerate(((0.22, -0.39), (0.3, -0.42), (0.38, -0.37))):
        d.ellipse([X(u) - L * 0.05, Y(v) - L * 0.05, X(u) + L * 0.05, Y(v) + L * 0.05], fill=RED)
    op = beak * 0.06
    d.polygon([(X(0.4), Y(-0.29)), (X(0.56), Y(-0.24 - op)), (X(0.4), Y(-0.2))], fill=ORANGE, outline=INK)
    if op > 0.01:
        d.polygon([(X(0.4), Y(-0.2)), (X(0.53), Y(-0.17 + op)), (X(0.4), Y(-0.15))], fill=ORANGE, outline=INK)
    d.ellipse([X(0.38) - L * 0.035, Y(-0.12) - L * 0.05, X(0.38) + L * 0.035, Y(-0.12) + L * 0.05], fill=RED)
    r = max(2, L * 0.03)
    d.ellipse([X(0.33) - r, Y(-0.27) - r, X(0.33) + r, Y(-0.27) + r], fill=INK)


CH_R = make_sprite(lambda d, cx, cy, L, v: chicken(d, cx, cy, L, v, False, "sr"), 56)
CH_L = make_sprite(lambda d, cx, cy, L, v: chicken(d, cx, cy, L, v, True, "sl"), 56)
CM_R = make_sprite(lambda d, cx, cy, L, v: chicken(d, cx, cy, L, v, False, "mr"), 74)
CM_L = make_sprite(lambda d, cx, cy, L, v: chicken(d, cx, cy, L, v, True, "ml"), 74)


def hen(img, x, y, right=True, tilt=0.0, big=False):
    """Paste an upright chicken sprite (tilt = small waddle angle)."""
    put(img, (CM_R if right else CM_L) if big else (CH_R if right else CH_L), x, y, 1, tilt)


class Flock(Swarm):
    """Swarm that keeps chickens upright: they face left or right, and hop while running."""
    def draw(self, img, t, big=False):
        if not hasattr(self, "face"):
            self.face = np.ones(len(self.p))
        act = t > self.delay
        vec = self.tg - self.p
        dist = np.linalg.norm(vec, axis=1) + 1e-6
        self.arr = dist < 8
        v = vec / dist[:, None] * self.sp[:, None] + self.g.normal(0, 1.6, vec.shape)
        v[self.arr] = self.g.normal(0, 0.6, (int(self.arr.sum()), 2))
        v[~act] = 0
        self.p += v
        run = act & ~self.arr
        self.face[run & (v[:, 0] > 0.5)] = 1
        self.face[run & (v[:, 0] < -0.5)] = -1
        order = np.argsort(self.p[:, 1])
        for i in order:
            if not act[i]:
                continue
            x, y = self.p[i]
            hop = 0 if self.arr[i] else -7 * abs(math.sin(t * 16 + i))
            hen(img, x, y + hop, self.face[i] > 0, 0.12 * math.sin(t * 14 + i) * (not self.arr[i]), big)


# ------------------------------------------------------------------ props
def road_h(d, y0, y1, key, scroll=0.0, x0=-40, x1=1120):
    d.rectangle([x0, y0, x1, y1], fill=ROAD)
    wline(d, [(x0, y0), (x1, y0)], w=8, key=key + "a")
    wline(d, [(x0, y1), (x1, y1)], w=8, key=key + "b")
    ym = (y0 + y1) / 2
    for i in range(-1, 10):
        x = x0 + (i * 150 - scroll) % 1500 - 150
        d.rectangle([x, ym - 7, x + 80, ym + 7], fill=YEL)


def road_v(d, x0, x1, key, y0=-40, y1=1080, scroll=0.0, dash=True):
    d.rectangle([x0, y0, x1, y1], fill=ROAD)
    wline(d, [(x0, y0), (x0, y1)], w=8, key=key + "a")
    wline(d, [(x1, y0), (x1, y1)], w=8, key=key + "b")
    if dash:
        xm = (x0 + x1) / 2
        for i in range(0, 12):
            y = y0 + (i * 130 + scroll) % 1560 - 130
            if y + 70 <= y0:
                continue
            d.rectangle([xm - 7, max(y, y0), xm + 7, y + 70], fill=YEL)


def globe(d, cx, cy, r, key="gl"):
    wblob(d, cx, cy, r, r, fill=SKY, w=10, key=key, off=(0, 0))
    for i, (dx, dy, rx, ry) in enumerate(((-0.35, -0.3, 0.32, 0.24), (0.3, 0.1, 0.3, 0.38), (-0.25, 0.45, 0.22, 0.14), (0.45, -0.5, 0.15, 0.1))):
        wblob(d, cx + dx * r, cy + dy * r, rx * r, ry * r, fill=GREEN, w=6, key=f"{key}l{i}")


def car(d, x, y, k=1.0, wheel=0.0, mood="happy", arms="down", t=0.0, name="kevin"):
    """Side-view car, (x, y) = centre of the road contact. Kevin sits at the wheel."""
    P = lambda u, v: (x + u * k, y + v * k)
    cab = [P(-150, -150), P(-95, -255), P(95, -255), P(160, -150)]
    wpoly(d, cab, fill=RED, w=8, key=name + "cab")
    win = [P(-122, -155), P(-80, -238), P(80, -238), P(130, -155)]
    d.polygon(win, fill=GLASS)
    kv = StickPerson(x + 5 * k, y - 196 * k, 0.42 * k, name)
    kv.draw(d, mood=mood, arms=arms, t=t)
    wline(d, win, w=6, key=name + "win", closed=True)
    wrect(d, x - 230 * k, y - 155 * k, x + 230 * k, y - 45 * k, fill=RED, w=8, key=name + "body", off=(7, 5))
    wline(d, [P(-10, -150), P(-10, -50)], w=5, key=name + "door")
    wblob(d, x + 222 * k, y - 118 * k, 14 * k, 18 * k, fill=YEL, w=5, key=name + "lamp")
    for i, wx in enumerate((-135, 135)):
        cx, cy = x + wx * k, y - 40 * k
        wblob(d, cx, cy, 44 * k, 44 * k, fill=(70, 70, 70), w=8, key=f"{name}wh{i}", off=(0, 0))
        wblob(d, cx, cy, 16 * k, 16 * k, fill=LIGHT, w=5, key=f"{name}hub{i}", off=(0, 0))
        for j in range(3):
            a = wheel + j * 2.094
            d.line([(cx, cy), (cx + 38 * k * math.cos(a), cy + 38 * k * math.sin(a))], fill=LIGHT, width=4)
    return kv


def kevin_window(c, x, y, k, name, arms="up"):
    """Redraw the car window (glass + panicking Kevin) on top of whatever is piled on the car."""
    P = lambda u, v: (x + u * k, y + v * k)
    win = [P(-122, -155), P(-80, -238), P(80, -238), P(130, -155)]
    layer = Image.new("RGB", c.img.size, GLASS)
    StickPerson(x + 5 * k, y - 196 * k, 0.42 * k, name).draw(ImageDraw.Draw(layer), mood="panic", arms=arms, t=c.t)
    mask = Image.new("L", c.img.size, 0)
    ImageDraw.Draw(mask).polygon(win, fill=255)
    c.img.paste(layer, (0, 0), mask)
    wline(c.d, win, w=7, key=name + "win2", closed=True)


def car_targets(x, y, k, n, seed):
    g = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        u, v = g.uniform(-330, 330), g.uniform(-320, 20)
        if -150 < u < 150 and -250 < v < -140:      # keep Kevin's window clear
            continue
        if abs(u) > 240 and v < -120:
            continue
        if v < -260 and abs(u) > 120:
            continue
        out.append((x + u * k, y + v * k))
    return np.array(out)


def trex(d, cx, cy, k, fill=GREEN, w=8, key="rex", eye=True):
    """A side-view T. rex doodle facing right, about 2k wide; feet at cy + 0.55k."""
    pts = [(-1.0, -0.05), (-0.62, -0.3), (-0.3, -0.38), (0.08, -0.45), (0.3, -0.56), (0.42, -0.8), (0.6, -0.88),
           (0.95, -0.82), (1.0, -0.7), (0.92, -0.62), (0.7, -0.6), (0.9, -0.52), (0.86, -0.46), (0.55, -0.45),
           (0.44, -0.3), (0.38, -0.12), (0.22, 0.02), (0.2, 0.2), (0.24, 0.48), (0.36, 0.55), (0.06, 0.55),
           (0.06, 0.48), (-0.06, 0.22), (-0.28, 0.08), (-0.62, 0.0)]
    pp = [(cx + u * k, cy + v * k) for u, v in pts]
    wpoly(d, pp, fill=fill, w=w, key=key, off=(6, 4))
    wline(d, [(cx + 0.38 * k, cy - 0.22 * k), (cx + 0.5 * k, cy - 0.16 * k), (cx + 0.52 * k, cy - 0.08 * k)], w=w, key=key + "arm")
    if eye:
        r = 0.035 * k
        d.ellipse([cx + 0.66 * k - r, cy - 0.76 * k - r, cx + 0.66 * k + r, cy - 0.76 * k + r], fill=INK)


def bone(d, cx, cy, k, key="bone"):
    wrect(d, cx - 230 * k, cy - 45 * k, cx + 230 * k, cy + 45 * k, fill=BONE, w=0, key=key + "s", off=(0, 0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            wblob(d, cx + sx * 250 * k, cy + sy * 55 * k, 70 * k, 70 * k, fill=BONE, w=9, key=f"{key}{sx}{sy}", off=(0, 0))
    d.rectangle([cx - 240 * k, cy - 44 * k, cx + 240 * k, cy + 44 * k], fill=BONE)
    wline(d, [(cx - 200 * k, cy - 48 * k), (cx + 200 * k, cy - 48 * k)], w=9, key=key + "t")
    wline(d, [(cx - 200 * k, cy + 48 * k), (cx + 200 * k, cy + 48 * k)], w=9, key=key + "b")
    for i in range(3):
        wline(d, [(cx - 120 * k + i * 90 * k, cy - 15 * k), (cx - 90 * k + i * 90 * k, cy + 12 * k)], w=4, col=(170, 150, 110), key=f"{key}c{i}")


def feathers(c, s, spawn, box, n=3):
    """Floating feather particles (spawned while `spawn`)."""
    fs = s.setdefault("feath", [])
    g = s.setdefault("fg", np.random.default_rng(11))
    if spawn:
        for _ in range(n):
            fs.append([g.uniform(box[0], box[2]), g.uniform(box[1], box[3]), g.uniform(-4, 4), g.uniform(-9, -3), g.uniform(0, 6)])
    for f in fs:
        f[0] += f[2] + 2 * math.sin(c.t * 4 + f[4]); f[1] += f[3]; f[3] = min(f[3] + 0.35, 2.2)
        a = math.sin(c.t * 5 + f[4]) * 0.6
        dx, dy = 16 * math.cos(a), 16 * math.sin(a)
        c.d.polygon([(f[0] - dx, f[1] - dy), (f[0] - dy * 0.4, f[1] + dx * 0.4), (f[0] + dx, f[1] + dy), (f[0] + dy * 0.4, f[1] - dx * 0.4)], fill=WHITE, outline=INK)
    s["feath"] = [f for f in fs if f[1] < 1100][-160:]


# ------------------------------------------------------------------ scenes
def hook(c):
    road_h(c.d, 610, 840, "hr")
    pop(c, "what if every chicken", 540, 140, 96)
    pop(c, "on earth", 540, 245, 96, at=0.55)
    pop(c, "crossed the road", 540, 365, 140, at=c.cue("crossed"), col=RED, face=BRUSH)
    pop(c, "at the same time?", 540, 490, 96, at=c.cue("exact"))
    go = c.cue("same")
    if c.t > go:
        c.once("go", "whoosh")
        g = (c.t - go) / 0.6
        if g < 1:
            dust(c.d, 540, 960, ease(g), key="hdust")
    for i in range(14):
        x = 72 + i * 72
        p = ease_in_out((c.t - go - (i % 5) * 0.05) / 0.8)
        y = lerp(935, 548, p)
        hop = -14 * abs(math.sin(c.t * 15 + i)) if 0 < p < 1 else -3 * abs(math.sin(c.t * 4 + i))
        hen(c.img, x, y + hop, i % 3 != 0, 0.15 * math.sin(c.t * 12 + i) if 0 < p < 1 else 0, big=False)
    if c.t > go:
        z = 1 + 0.08 * math.exp(-(c.t - go) / 0.4)
        c.camera(zoom=z, focus=(540, 560))


def count(c):
    s = c.state
    if "drops" not in s:
        g = np.random.default_rng(5)
        n = 62
        ts = np.sort(g.uniform(0.05, 3.0, n)); cols = g.integers(0, 16, n); fl = g.integers(0, 2, n)
        h = [0] * 16; land = []
        for col in cols:
            land.append(1005 - 28 - h[col] * 40); h[col] += 1
        s["drops"] = list(zip(ts, cols, land, fl, g.uniform(-8, 8, n)))
    for ti, col, ly, f, jx in s["drops"]:
        if c.t < ti:
            continue
        y = min(330 + 0.5 * 3400 * (c.t - ti) ** 2, ly)
        hen(c.img, 85 + col * 61 + jx, y, bool(f), 0 if y >= ly else 0.3 * math.sin(c.t * 9 + col))
    pop(c, "chickens alive right now:", 540, 60, 74, col=RED)
    counter(c, 540, 170, 25_000_000_000, at=0.1, dur=2.4, size=130)
    pop(c, "(over 25 billion  -  source: UN FAO)", 540, 262, 42, at=2.5, col=GREY, sfx=None)
    tm = c.cue("three") - 0.45
    if c.t > tm:
        k = back((c.t - tm) / 0.3)
        if k > 0.05:
            wrect(c.d, 540 - 410 * k, 535 - 235 * k, 540 + 410 * k, 535 + 235 * k, fill=WHITE, w=10, key="cpanel", off=(0, 0))
        if k > 0.9:
            kv = StickPerson(300, 395, 0.5, "kevin")
            kv.draw(c.d, mood="worried", t=c.t)
            text(c.d, 300, 690, "1 human", 60)
    tt = c.cue("three")
    for i in range(3):
        a = tt + i * 0.18
        if c.t > a:
            c.once(f"ck3{i}", "pop")
            p = back((c.t - a) / 0.25)
            y = 585 - i * 92 - 30 * (1 - p)
            chicken(c.d, 720, y, 125 * max(p, 0.05), i, flip=True, key=f"tow{i}", beak=0.5 + 0.5 * math.sin(c.t * 14 + i))
    if c.t > tt + 0.6:
        text(c.d, 720, 690, "3+ chickens", 60, RED)
    th = c.cue("human")
    if c.t > th:
        k = back((c.t - th) / 0.3)
        wblob(c.d, 540, 900, 330 * k, 85 * k, fill=WHITE, w=0, key="obg", off=(0, 0))
    stamp(c, "OUTNUMBERED", 540, 900, 100, at=th, ang=-5)


def roads(c):
    s = c.state
    sp = c.cue("Spread")
    if "paths" not in s:
        g = np.random.default_rng(8)
        paths = []
        for _ in range(34):
            a = g.uniform(0, 2 * np.pi); r = 270 * math.sqrt(g.random())
            p = [(540 + r * math.cos(a), 600 + r * math.sin(a))]
            h = g.uniform(0, 2 * np.pi)
            for _ in range(7):
                h += g.normal(0, 0.5)
                x, y = p[-1][0] + 55 * math.cos(h), p[-1][1] + 55 * math.sin(h)
                if math.hypot(x - 540, y - 600) > 285:
                    break
                p.append((x, y))
            if len(p) > 2:
                paths.append(p)
        s["paths"] = paths
    if c.t < sp + 0.5:
        globe(c.d, 540, 600, 300, "rg")
        nshow = int(len(s["paths"]) * ease(c.t / 2.6))
        for i, p in enumerate(s["paths"][:nshow]):
            wline(c.d, p, w=7, col=(80, 80, 80), key=f"rp{i}", amp=2)
        if 0 < nshow < len(s["paths"]):
            c.once("scrib", "scribble")
        counter(c, 540, 95, 64_000_000, at=0.1, dur=2.2, size=130, fmt="{:,} km")
        pop(c, "of road on earth", 540, 210, 80, at=c.cue("road") - 0.1)
        if c.t > sp:
            c.once("dive", "whoosh")
            z = 1 + 5 * clamp((c.t - sp) / 0.5) ** 2
            c.camera(zoom=z, focus=(560, 640))
        return
    t2 = c.t - sp - 0.5
    road_h(c.d, 340, 560, "ra")
    for i in range(9):
        x = (i * 165 + 60 + t2 * 40) % 1485 - 160
        hen(c.img, x, 445 - 4 * abs(math.sin(c.t * 8 + i)), True, 0.08 * math.sin(c.t * 8 + i), big=True)
    i0 = int(((540 - 60 - t2 * 40) % 1485) // 165)
    xa = (i0 * 165 + 60 + t2 * 40) % 1485 - 160
    if 100 < xa < 820:
        wline(c.d, [(xa, 300), (xa + 165, 300)], w=6, col=RED, key="rul")
        for j, xx in enumerate((xa, xa + 165)):
            wline(c.d, [(xx, 280), (xx, 320)], w=6, col=RED, key=f"rult{j}")
        text(c.d, xa + 82, 255, "~2 m", 64, RED)
    pop(c, "1 chicken every 2 meters", 540, 110, 84, at=sp + 0.6)
    te = c.cue("every", nth=1)
    if c.t > te:
        y = lerp(1300, 0, ease((c.t - te) / 0.4))
        road_h(c.d, 610 + y, 810 + y, "rb")
        for i in range(9):
            x = (i * 165 + 200 - t2 * 40) % 1485 - 160
            hen(c.img, x, 705 + y - 4 * abs(math.sin(c.t * 8 + i)), False, 0.08 * math.sin(c.t * 8 + i), big=True)
    stamp(c, "EVERY ROAD ON EARTH", 540, 950, 84, at=c.cue("Earth", nth=1), ang=-4)
    c.camera(zoom=1 + 0.6 * math.exp(-t2 / 0.25))


def kevin(c):
    s = c.state
    ts = c.cue("stepped")
    stop = ts + 0.35
    sp = 26 * (1 - ease((c.t - stop) / 0.5)) if c.t > stop else 26
    s["x"] = s.get("x", 0.0) + sp
    s["wh"] = s.get("wh", 0.0) + sp / 44
    for i in range(5):     # trees scroll past
        x = (i * 290 + 100 - s["x"] * 0.6) % 1450 - 180
        wline(c.d, [(x, 760), (x, 640)], w=10, col=BROWN, key=f"trk{i}")
        wblob(c.d, x, 600, 70, 64, fill=GREEN, w=7, key=f"tre{i}")
    road_h(c.d, 760, 1000, "kr", scroll=s["x"])
    bump = 3 * math.sin(c.t * 30) if sp > 2 else 0
    panic = c.t > ts
    fl = s.setdefault("flock", Flock(CH_R, car_targets(520, 880, 1.0, 260, 3), start=ts, end=ts + 1.6, speed=(10, 17), seed=4))
    kv = car(c.d, 520, 880 + bump, 1.0, wheel=s["wh"], mood="panic" if panic else "happy", arms="up" if c.t > stop + 0.4 else "down", t=c.t)
    if c.t > stop and c.t < stop + 0.6:
        dust(c.d, 300, 860, ease((c.t - stop) / 0.6), key="skid")
    if c.t > stop:
        if c.once("brake", "thud"):
            pass
        p = math.exp(-(c.t - stop) / 0.3)
        c.camera(zoom=1 + 0.1 * p, focus=(520, 700))
    fl.draw(c.img, c.t)
    if panic:
        kevin_window(c, 520, 880 + bump, 1.0, "kevin", arms="up" if c.t > stop + 0.4 else "down")
    feathers(c, s, ts + 0.5 < c.t < ts + 2.2, (150, 600, 900, 900), n=2)
    tn = c.cue("no")
    if c.t < ts:
        pop(c, "on the way to work", 540, 95, 84)
        kv.name_tag(c.d, dx=320, dy=-150)
    if c.t > tn:
        z = ease((c.t - tn) / 1.5)
        c.camera(zoom=1 + 0.18 * z, focus=(540, 420))
        k = back((c.t - tn) / 0.3)
        wblob(c.d, 540, 260, 400 * k, 80 * k, fill=WHITE, w=0, key="kbg", off=(0, 0))
    stamp(c, "COMMUTE: CANCELLED", 540, 260, 78, at=tn, ang=-6)


def speed(c):
    stamp(c, "GOOD NEWS", 540, 115, 90, at=0.0, ang=-4, col=GREEN, sfx="pop")
    # speedometer
    gx, gy, gr = 260, 300, 140
    c.d.arc([gx - gr, gy - gr, gx + gr, gy + gr], 180, 360, fill=INK, width=10)
    for i in range(6):
        a = math.pi + math.pi * i / 5
        c.d.line([(gx + (gr - 30) * math.cos(a), gy + (gr - 30) * math.sin(a)), (gx + gr * math.cos(a), gy + gr * math.sin(a))], fill=INK, width=6)
    tn = c.cue("nine")
    v = 9 * back((c.t - tn) / 0.6) if c.t > tn else 0.6 * math.sin(c.t * 6) + 0.6
    a = math.pi + math.pi * v / 15
    wline(c.d, [(gx, gy), (gx + (gr - 20) * math.cos(a), gy + (gr - 20) * math.sin(a))], w=9, col=RED, key="needle")
    wblob(c.d, gx, gy, 14, 14, fill=INK, w=4, key="hub")
    pop(c, "9 mph", gx, gy + 60, 84, at=tn, col=RED, face=BRUSH)
    # stopwatch
    sx, sy, sr = 840, 270, 105
    wline(c.d, [(sx, sy - sr), (sx, sy - sr - 25)], w=10, key="swn")
    wrect(c.d, sx - 25, sy - sr - 45, sx + 25, sy - sr - 25, fill=INK, w=4, key="swb")
    wblob(c.d, sx, sy, sr, sr, fill=WHITE, w=9, key="sw", off=(0, 0))
    run0 = c.cue("two")
    el = clamp(c.t - run0, 0, 1.75)
    ah = -math.pi / 2 + 2 * math.pi * el / 2.0
    c.d.line([(sx, sy), (sx + 40 * math.cos(ah), sy + 40 * math.sin(ah))], fill=RED, width=6)
    text(c.d, sx, sy + 40, f"{el:.2f} s", 50)
    # the road
    road_v(c.d, 360, 720, "sv", y0=470, y1=1080)
    wline(c.d, [(360, 440), (720, 440)], w=6, col=RED, key="wid")
    for j, xx in enumerate((360, 720)):
        wline(c.d, [(xx, 420), (xx, 460)], w=6, col=RED, key=f"widt{j}")
    pop(c, "2 lanes: ~7 m", 540, 395, 60, at=run0 - 0.2, col=RED, sfx=None)
    p = el / 1.75
    x = lerp(230, 860, p)
    running = 0 < p < 1
    if running:
        c.once("dash", "whoosh")
        for i in range(7):
            yy = 660 + i * 22
            ln = 90 + 60 * ((i * 37) % 3)
            c.d.line([(x - 120 - ln, yy), (x - 110, yy)], fill=INK, width=5)
    y = 760 - (18 * abs(math.sin(c.t * 22)) if running else 4 * abs(math.sin(c.t * 5)))
    chicken(c.d, x, y, 190, 0, key="sprint", beak=0.6 if running else 0.0)
    if p >= 1:
        if c.t - run0 - 1.75 < 0.5:
            dust(c.d, 860, 850, ease((c.t - run0 - 1.75) / 0.5), key="sdust")
        stamp(c, "ABOUT 2 SECONDS", 540, 600, 80, at=run0 + 1.75, ang=-5)


def loop(c):
    road_xs = (190, 540, 890)
    for i, xm in enumerate(road_xs):
        road_v(c.d, xm - 95, xm + 95, f"lr{i}", y0=170, y1=1080, scroll=c.t * 60)
        text(c.d, xm, 200, f"road {i + 1}", 56, RED if i else INK)
    for r in range(5):
        y = 330 + r * 150
        for j in range(4):
            x = (j * 300 + r * 110 + c.t * 260) % 1200 - 60
            hen(c.img, x, y - 8 * abs(math.sin(c.t * 14 + j + r)), True, 0.12 * math.sin(c.t * 12 + j + r))
    ta = c.cue("another")
    tt = c.cue("traffic")
    if c.t < tt:
        stamp(c, "BAD NEWS", 540, 75, 96, at=0.0, ang=4, sfx="bonk")
    z = 2.2 - 1.2 * ease((c.t - ta + 0.2) / 1.4)
    if c.t > ta - 0.2:
        c.once("zoomout", "whoosh")
    if c.t < tt:
        c.camera(zoom=z, focus=(lerp(190, 540, ease((c.t - ta + 0.2) / 1.4)), lerp(560, 520, ease((c.t - ta) / 1.4))))
    else:
        k = back((c.t - tt) / 0.35)
        if k > 0.05:
            wrect(c.d, 540 - 380 * k, 600 - 330 * k, 540 + 380 * k, 600 + 330 * k, fill=WHITE, w=12, key="tv", off=(0, 0))
            wline(c.d, [(540 - 120 * k, 600 - 330 * k), (540 - 200 * k, 600 - 420 * k)], w=8, key="ant1")
            wline(c.d, [(540 + 120 * k, 600 - 330 * k), (540 + 200 * k, 600 - 420 * k)], w=8, key="ant2")
        if k > 0.9:
            c.d.rectangle([175, 290, 905, 370], fill=RED)
            text(c.d, 540, 330, "TRAFFIC REPORT", 62, WHITE, BRUSH)
            text(c.d, 260, 410, "LIVE", 48, RED)
            chicken(c.d, 520, 680, 360, 1, key="anchor", beak=0.5 + 0.5 * math.sin(c.t * 16))
            bubble(c.d, 760, 430, "bawk.", 56, key="bawk")
        c.once("tvpop", "pop")
        c.camera(zoom=1.0 + 0.06 * ease((c.t - tt) / 2), focus=(540, 560))


def twist(c):
    s = c.state
    tsc, tcl, tth = c.cue("Scientists"), c.cue("closest"), c.cue("This")
    if c.t < tsc:
        speedlines(c.d, 540, 520, 300, 1000, 44, "tsp")
        stamp(c, "PLOT TWIST", 540, 520, 170, at=max(0.15, c.cue("twist") - 0.5), ang=-6)
    elif c.t < tcl:
        pop(c, "a real T. rex bone", 540, 150, 96, at=tsc)
        bone(c.d, 540, 520, 1.0 + 0.04 * math.sin(c.t * 3))
        tp = c.cue("proteins")
        if c.t > tp:     # magnifying glass scanning the bone
            u = (c.t - tp) * 1.6
            mx, my = 540 + 230 * math.sin(u), 500 + 40 * math.cos(u * 1.3)
            wblob(c.d, mx, my, 95, 95, w=12, key="lens", off=(0, 0))
            wline(c.d, [(mx + 68, my + 68), (mx + 150, my + 150)], w=22, col=BROWN, key="lensh")
            pop(c, "proteins: tested", 540, 790, 84, at=tp, col=RED)
        text(c.d, 540, 880, "(asara et al. 2007, organ et al. 2008)", 42, GREY)
    elif c.t < tth:
        rays(c.d, 800, 600, c.t, r0=190, r1=380)
        pop(c, "closest living match:", 540, 120, 90, at=tcl)
        trex(c.d, 270, 610, 210, key="rx1")
        text(c.d, 270, 880, "T. rex", 70)
        tc = c.cue("chicken")
        p = back((c.t - tcl - 0.2) / 0.4)
        if p > 0.05:
            chicken(c.d, 800, 600, 300 * p, 2, flip=True, key="match", beak=0.3 + 0.3 * math.sin(c.t * 10))
        text(c.d, 540, 560, "=", 150, RED, BRUSH)
        if c.t > tc:
            c.flash("matchflash", (255, 240, 150))
            for i, (sx, sy) in enumerate(((650, 380), (960, 420), (680, 800), (960, 760))):
                sparkle(c.d, sx, sy, 22 + 18 * (0.5 + 0.5 * math.sin(c.t * 8 + i * 1.7)), f"tsp{i}")
        stamp(c, "THE CHICKEN", 660, 900, 88, at=tc, ang=-5, sfx="pop")
    else:
        t3 = c.t - tth
        wline(c.d, [(-40, 900), (1120, 900)], w=8, key="tground")
        rx = 330 + t3 * 70
        step = abs(math.sin(t3 * 3.2))
        trex(c.d, rx, 900 - 0.55 * 380 - 14 * step, 380, fill=(205, 205, 205), w=7, key="shadowrex", eye=True)
        m = s.setdefault("mig", March(22, CM_R, 1050, 870, gap=78, speed=6, direction=1))
        m.draw(c.img, c.t)
        if t3 > 0.2:
            c.once("rexstep", "thud")
            if t3 < 0.8:
                dust(c.d, rx + 60, 890, ease((t3 - 0.2) / 0.6), key="rexdust")
        td = c.cue("dinosaur")
        boom(c, int(330 + (td - tth) * 70) + 120, 900, 150, at=td)
        stamp(c, "DINOSAUR MIGRATION", 540, 220, 92, at=td + 0.05, ang=-4, sfx=None)
        z = ease(t3 / 3.0)
        c.camera(zoom=1 + 0.1 * z, focus=(540, 610))


def ring_pt(cx, cy, rx, ry, th, phi):
    x, y = rx * math.cos(th), ry * math.sin(th)
    return cx + x * math.cos(phi) - y * math.sin(phi), cy + x * math.sin(phi) + y * math.cos(phi)


def ring(c, cx, cy, rx, ry, phi, front, key, n_ch, speed, t, off=0.0):
    """Half of a ring road around the globe (front=True: the half in front), plus its chickens."""
    rng_ = (0, math.pi) if front else (math.pi, 2 * math.pi)
    pts = [ring_pt(cx, cy, rx, ry, rng_[0] + (rng_[1] - rng_[0]) * i / 40, phi) for i in range(41)]
    c.d.line(pts, fill=ROAD, width=46, joint="curve")
    for i in range(0, 40, 4):
        c.d.line(pts[i:i + 2], fill=YEL, width=6)
    for j in range(n_ch):
        th = (off + j * 2 * math.pi / n_ch + t * speed) % (2 * math.pi)
        if (th < math.pi) != front:
            continue
        x, y = ring_pt(cx, cy, rx, ry, th, phi)
        x2, _ = ring_pt(cx, cy, rx, ry, th + 0.01 * np.sign(speed), phi)
        hen(c.img, x, y - 22 - 5 * abs(math.sin(t * 12 + j)), x2 > x, 0, big=False)


def kicker(c):
    tn = c.cue("Now")
    if c.t < tn:
        k = back(c.t / 0.35)
        wrect(c.d, 540 - 400 * k, 520 - 330 * k, 540 + 400 * k, 520 + 330 * k, fill=PAPER, w=9, key="paper", off=(8, 6))
        if k > 0.9:
            pop(c, "\"why did the chicken", 540, 330, 80, at=0.35)
            pop(c, "cross the road?\"", 540, 430, 80, at=0.6, sfx=None)
            text(c.d, 540, 790, "(printed in 1847, The Knickerbocker)", 42, GREY)
        pop(c, "1847", 540, 610, 200, at=c.cue("1847"), col=RED, face=BRUSH)
        c.camera(zoom=1 + 0.08 * ease(c.t / tn), focus=(540, 520))
        return
    cx, cy = 540, 620
    t2 = c.t - tn
    ta = c.cue("always")
    two = c.t > ta
    ring(c, cx, cy, 420, 120, -0.18, False, "r1", 16, 0.9, c.t)
    if two:
        ring(c, cx, cy, 380, 110, 0.9, False, "r2", 12, -1.1, c.t, 0.4)
    globe(c.d, cx, cy, 250, "kg")
    ring(c, cx, cy, 420, 120, -0.18, True, "r1", 16, 0.9, c.t)
    if two:
        c.once("ring2", "whoosh")
        ring(c, cx, cy, 380, 110, 0.9, True, "r2", 12, -1.1, c.t, 0.4)
    stamp(c, "MYSTERY: SOLVED", 540, 110, 100, at=c.cue("know"), ang=-5)
    pop(c, "there's always another road", 540, 960, 70, at=ta + 0.3, col=RED)
    c.camera(zoom=1.25 - 0.25 * ease(t2 / 0.6), focus=(540, 560))


def cta(c):
    road_h(c.d, 800, 1000, "ctr", scroll=c.t * 80)
    for j in range(7):
        x = (j * 170 + c.t * 220) % 1190 - 60
        hen(c.img, x, 885 - 8 * abs(math.sin(c.t * 14 + j)), True, 0.12 * math.sin(c.t * 12 + j), big=True)
    wrect(c.d, 110, 110, 970, 730, fill=WHITE, w=10, key="ctabox", off=(0, 0))
    pop(c, "what should we", 540, 230, 100)
    pop(c, "simulate next?", 540, 375, 150, at=0.25, col=RED, face=BRUSH)
    pop(c, "drop it in the comments", 540, 530, 80, at=0.5, sfx=None)
    y = 600 + 14 * math.sin(c.t * 8)
    arrow(c.d, 540, y, 540, y + 80, w=10, col=INK, key="cta")


def thumbnail(c):
    """Kevin's car buried mid-swarm by a flood of chickens. No text."""
    s = c.state
    road_h(c.d, 700, 1040, "thr")
    speedlines(c.d, 540, 560, 420, 1150, 46, "thsp", w=7)
    fl = s.setdefault("flock", Flock(CM_R, car_targets(540, 860, 1.35, 260, 7), start=0.0, end=2.0, speed=(10, 16), seed=8))
    car(c.d, 540, 860, 1.35, wheel=0.3, mood="panic", arms="up", t=0.3, name="thk")
    fl.draw(c.img, c.t, big=True)
    kevin_window(c, 540, 860, 1.35, "thk")
    feathers(c, s, c.t > 0.8, (100, 300, 980, 800), n=2)


SCENES = {"hook": hook, "count": count, "roads": roads, "kevin": kevin, "speed": speed,
          "loop": loop, "twist": twist, "kicker": kicker, "cta": cta}
