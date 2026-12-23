from engine.kit import *

# Deranged-look pilot: "Every hair you've ever lost just came back."
HAIRC = (52, 36, 24)        # dark brown hair ink
MOUND = (74, 54, 36)


def hair(d, cx, cy, L, var):
    pts = [(cx - L / 2 + i * L / 8, cy + math.sin(i * 1.4 + var * 2) * L * 0.13) for i in range(9)]
    wline(d, pts, w=max(3, int(L * 0.09)), col=HAIRC, key=f"hair{var}", amp=1.0)

HAIR = make_sprite(hair, 62, variants=3)
HAIR_S = make_sprite(hair, 40, variants=3)


def floor(d):
    wline(d, [(40, 840), (540, 846), (1040, 838)], w=6, col=INK, key="floor", amp=2)


def mound(d, top_y, key="mound", x0=-20, x1=1100):
    """A hill of hair from the bottom of the stage up to top_y, with strands on its surface."""
    if top_y >= 1040:
        return
    pts = [(x0, 1060)]
    n = 14
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        bump = math.sin(i * 1.7) * 26 + math.sin(i * 0.6) * 18
        hump = -90 * math.sin(math.pi * i / n)
        pts.append((x, top_y + bump + hump + 60))
    pts.append((x1, 1060))
    wpoly(d, pts, fill=MOUND, key=key)
    for j in range(26):
        x = x0 + (x1 - x0) * ((j * 37) % 100) / 100
        y = top_y + 70 + (j * 53) % max(40, int(1040 - top_y - 60))
        wline(d, [(x - 34, y), (x - 12, y - 10), (x + 10, y + 4), (x + 34, y - 6)], w=4, col=(30, 20, 12), key=f"{key}s{j}")


def falling(c, n=26, seed=1):
    """Hairs drifting down like slow snow."""
    g = c.state.setdefault("fall_rng", np.random.default_rng(seed))
    ps = c.state.setdefault("fall", [[g.uniform(40, 1040), g.uniform(-900, 0), g.uniform(1.5, 3.2), g.uniform(0, 6)] for _ in range(n)])
    for p in ps:
        p[1] += p[2]
        if p[1] > 1060:
            p[1] = -40
        put(c.img, HAIR_S, p[0] + 18 * math.sin(c.T * 0 + p[3] + p[1] / 90), p[1], 1, 0.35 * math.cos(p[1] / 60 + p[3]))


def hook(c):
    k = StickPerson(540, 360, 0.95, "kevin")
    floor(c.d)
    k.draw(c.d, mood="stare", t=c.t)
    if "sw" not in c.state:   # already creeping in when the video starts: no empty first frame
        from PIL import Image as _I
        sw = Swarm(HAIR, k.targets(260, seed=2), start=0.0, end=2.6, speed=(3, 6), seed=4)
        scratch = _I.new("RGB", (8, 8))
        for _ in range(38):
            sw.draw(scratch, 1.2)
        c.state["sw"] = sw
    c.state["sw"].draw(c.img, c.t + 1.2)
    c.camera(zoom=1.0 + 0.22 * ease(clamp(c.t / c.T, 0, 1)), focus=(540, 430))


def day(c):
    falling(c)
    k = StickPerson(250, 470, 0.62, "kevin")
    floor(c.d)
    k.draw(c.d, mood="stare", t=c.t)
    counter(c, 700, 390, 100, at=0.15, dur=1.4, size=230, col=RED, face=BRUSH)
    if c.t > 1.0:
        text(c.d, 700, 560, "a day", 96)


def total(c):
    p = clamp(c.t / (c.T * 0.85), 0, 1)
    k = StickPerson(540, 360, 0.95, "kevin")
    k.draw(c.d, mood="stare", t=c.t)
    mound(c.d, lerp(1040, 470, ease(p)))
    counter(c, 540, 120, 2000000, at=0.2, dur=2.2, size=150, col=RED, face=BRUSH)
    c.camera(zoom=1.0 + 0.08 * p, focus=(540, 420))


def miles(c):
    p = clamp(c.t / (c.T * 0.9), 0, 1)
    k = StickPerson(150, 600, 0.42, "kevin")
    wline(c.d, [(40, 820), (1040, 815)], w=5, col=INK, key="road", amp=2)
    for i, x in enumerate((420, 640, 860)):
        if p > 0.25 + 0.2 * i:
            wline(c.d, [(x, 815), (x, 760)], w=5, col=INK, key=f"post{i}")
            text(c.d, x, 730, f"{(i + 1) * 200}", 54, INK)
    # one hair leaves his head and keeps going, past the edge
    n = 60
    pts = []
    for i in range(int(n * p) + 2):
        u = i / n
        x = 175 + u * 1000
        y = 575 + math.sin(u * 22) * 26 - u * 120
        pts.append((x, y))
    wline(c.d, pts, w=6, col=HAIRC, key="strand", amp=1.5)
    k.draw(c.d, mood="stare", t=c.t)
    counter(c, 600, 150, 600, at=0.2, dur=2.6, size=150, col=RED, face=BRUSH, fmt="{:,} miles")


def kevin(c):
    falling(c, n=14, seed=3)
    k = StickPerson(540, 470, 2.3, "kevin")
    k.draw(c.d, mood="stare", t=c.t)
    c.camera(zoom=1.0 + 0.12 * ease(clamp(c.t / c.T, 0, 1)), focus=(540, 470))


def brush(c):
    k = StickPerson(300, 330, 0.9, "kevin")
    mound(c.d, 520, key="m2", x0=420, x1=1100)
    k.draw(c.d, mood="stare", arms="point", t=c.t)
    hx, hy = 300 + 190 * 0.9, 330 + 120 * 0.9
    s = math.sin(c.t * 5.5) * 60
    bx, by = hx + 120, hy + 120 + s
    wline(c.d, [(hx, hy), (bx, by)], w=10, col=(110, 70, 40), key="handle")
    wrect(c.d, bx - 10, by - 10, bx + 90, by + 30, fill=(150, 95, 55), w=6, key="brushhead")
    for i in range(7):
        wline(c.d, [(bx + i * 13, by + 30), (bx + i * 13, by + 52)], w=3, key=f"bristle{i}")
    falling(c, n=10, seed=5)


def yours(c):
    k = StickPerson(540, 360, 1.5, "kevin")
    k.draw(c.d, mood="stare", t=c.t)
    tg = c.state.setdefault("tg", np.column_stack([np.random.default_rng(9).uniform(80, 1000, 220), np.random.default_rng(10).uniform(960, 1030, 220)]))
    sw = c.state.setdefault("sw", Swarm(HAIR, tg, start=0.0, end=1.4, speed=(5, 9), seed=6, edges="all"))
    sw.draw(c.img, c.t)
    if c.t > 0.5:
        text(c.d, 540, 230, "you're next", 96, RED, BRUSH)
    c.camera(zoom=1.0 + 0.1 * ease(clamp(c.t / c.T, 0, 1)), focus=(540, 560))


def thumbnail(c):
    k = StickPerson(540, 360, 0.95, "kevin")
    k.draw(c.d, mood="stare", t=c.t)
    mound(c.d, 470)
    sw = c.state.setdefault("sw", Swarm(HAIR, k.targets(160, seed=2)[:80], start=0.0, end=1.5, seed=4))
    sw.draw(c.img, c.t)


SCENES = {"hook": hook, "day": day, "total": total, "miles": miles, "kevin": kevin, "brush": brush, "yours": yours}
