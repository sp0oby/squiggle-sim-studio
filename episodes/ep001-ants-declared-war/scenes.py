"""ep001: What if every ant on Earth declared war on humans?  (the reference episode)

One function per script line (same keys as script.json). Each receives c (see docs/Engine-API.md):
c.t seconds into this scene, c.T scene length, c.cue("word") when a word is spoken, c.d/c.img to draw on,
c.state for anything that must persist between frames (swarms, marchers).
The stage is 1080 x 1040. Components (pop, stamp, boom, counter, bars, checklist) add their own sounds.
"""
from engine.kit import *

ANT = ant_sprites(30)
ANT_S = ant_sprites(17)


def hook(c):
    s = c.state
    s.setdefault("ants", Wander(150, ANT, seed=1)).draw(c.img)
    wrect(c.d, 110, 130, 970, 950, fill=WHITE, w=10, key="hookbox", off=(0, 0))
    boom(c, 540, 625, 120, at=2.2)
    pop(c, "what if every ant", 540, 230, 100, at=0.0)
    pop(c, "on earth", 540, 340, 100, at=0.6)
    pop(c, "declared", 540, 455, 100, at=1.6)
    pop(c, "WAR", 540, 625, 170, at=2.2, col=RED, face=BRUSH, sfx=None)
    pop(c, "on humans?", 540, 810, 100, at=2.9)
    for k in range(9):   # the ant army marches along the bottom
        put(c.img, ANT, -400 + k * 70 + c.t * 170, 1005)
    flag(c.d, -400 + 8 * 70 + 50 + c.t * 170, 1010, c.t, "army", h=110)


def count(c):
    pop(c, "ants on earth:", 540, 70, 80, col=RED)
    counter(c, 540, 190, 20_000_000_000_000_000, at=0.0, dur=2.6, size=120)
    text(c.d, 540, 290, "(source: schultheiss et al., PNAS 2022)", 40, GREY)
    t2 = c.cue("two")
    pop(c, "÷ 8.2 billion humans", 540, 430, 90, at=t2)
    if c.t > t2:
        wline(c.d, [(170, 510), (910, 516)], w=8, key="div")
    pop(c, "2,400,000", 540, 640, 200, at=t2 + 0.5, col=RED, face=BRUSH)
    pop(c, "ants each", 540, 770, 84, at=t2 + 0.6, sfx=None)
    stamp(c, "INCLUDING YOU.", 540, 930, 100, at=c.cue("Including"), ang=5)


def kitchen(c):
    s = c.state
    if "x" not in s:
        g = np.random.default_rng(4)
        s.update(x=g.uniform(-300, 1400, 150), dir=g.choice([-1, 1], 150), y=g.uniform(560, 595, 150), sp=g.uniform(4, 8, 150))
    pop(c, "phase 1:", 540, 50, 70, col=RED)
    pop(c, "take the kitchen", 540, 150, 110, at=0.2)
    wrect(c.d, -20, 600, 1100, 650, fill=(185, 122, 87), key="top")
    wrect(c.d, 10, 650, 1070, 1000, fill=(225, 170, 120), key="cab")
    for i, x in enumerate((60, 420, 780)):
        wrect(c.d, x, 690, x + 250, 960, key=f"door{i}")
        wblob(c.d, x + 220, 825, 10, 10, fill=INK, w=4, key=f"knob{i}")
    h = 1 - ease((c.t - 1.2) / (c.T * 0.85))     # the sandwich gets carried away
    if h > 0.04:
        w = 290 * h
        wblob(c.d, 540, 575, w, 26, fill=TAN, key="b1")
        wblob(c.d, 540, 545, w * 1.05, 14, fill=(250, 220, 60), key="ch")
        wblob(c.d, 540, 525, w * 0.95, 15, fill=(230, 50, 45), key="tom")
        wline(c.d, [(540 - w * 1.05 + i * w * 2.1 / 10, 506 + (10 if i % 2 else -6)) for i in range(11)], w=12, col=GREEN, key="let", amp=2)
        wblob(c.d, 540, 475, w, 38, fill=TAN, key="b2")
    xs, ds = s["x"], s["dir"]
    xs += ds * s["sp"]
    wr = (xs < -60) | (xs > 1140)
    xs[wr] = np.where(ds[wr] > 0, -50, 1130)
    for x, dr, y in zip(xs, ds, s["y"]):
        put(c.img, ANT, x, y, dr, 0)
        if dr < 0:   # ants heading home carry a crumb
            c.d.rectangle([x - 26, y - 24, x - 12, y - 12], fill=TAN, outline=INK, width=3)
    fall = c.T * 0.62
    stamp(c, "KITCHEN: FALLEN", 540, 330, 110, at=fall)
    if c.t > fall:
        flag(c.d, 540, 600, c.t, "kflag", h=60 + 120 * ease((c.t - fall) / 0.4))


def kevin(c):
    s = c.state
    k = s.setdefault("kevin", StickPerson(540, 330, 1.0, "kevin"))
    sw = s.setdefault("swarm", Swarm(ANT_S, k.targets(2400, seed=2), start=0.3, end=c.T * 0.6, seed=3))
    frac = sw.arrived_frac()
    pop(c, "phase 2:", 540, 40, 70, col=RED)
    pop(c, "everyone vs 2.4M ants", 540, 130, 100, at=0.2)
    if frac > 0.12:
        speedlines(c.d, 540, 450, 330, 1100, 46, "kspeed")
    wline(c.d, [(140, 805), (940, 805)], w=6, key="ground")
    k.draw(c.d, mood="panic" if frac > 0.12 else "calm", arms="up" if frac > 0.12 else "down", t=c.t)
    k.name_tag(c.d)
    sw.draw(c.img, c.t)
    wrect(c.d, 180, 880, 900, 990, fill=WHITE, w=6, key="cbox", off=(0, 0))
    text(c.d, 540, 935, f"ants on kevin: {sw.arrived_count() * 1000:,}", 62)
    stamp(c, "RESULT: NOT GREAT", 540, 520, 96, at=c.T * 0.84, ang=8)
    z = ease((c.t - c.T * 0.5) / (c.T * 0.4))      # push in on Kevin as he disappears
    c.camera(zoom=1 + 0.45 * z, focus=(540, 520 - 100 * z))


def jeans(d, cx, cy, sq):
    for i, dx in enumerate((-72, 72)):
        wblob(d, cx + dx, cy, 82 * (1 + sq * 0.15), 92 * (1 - sq * 0.15), fill=BLUE, w=9, key=f"cheek{i}", off=(6, 4))
    wline(d, [(cx, cy - 80), (cx, cy + 40)], w=7, key="crack")
    wrect(d, cx - 220, cy - 150, cx + 220, cy - 92, fill=BLUE, w=8, key="belt", off=(6, 4))
    wrect(d, cx - 120, cy - 60, cx - 50, cy - 10, w=5, key="pocket")


def twist(c):
    pop(c, "plot twist", 540, 60, 110, col=RED, face=BRUSH)
    stamp(c, "STRATEGY: SIT ON THEM", 540, 190, 80, at=c.cue("If"), ang=-5)
    base, top = 880, 420
    g = bars(c, [("all humans", 100, SKIN), ("all ants", 20, BROWN)], base=base, top=top, at=0.3)
    ant_top = base - (base - top) * 0.2 * (g or 0)
    if g and g > 0.95:
        text(c.d, 350, top - 50, "100%", 70)
        text(c.d, 730, ant_top - 120, "20%", 70)
        for i in range(5):
            put(c.img, ANT, 640 + i * 45, ant_top - 25)
    ts = c.cue("sat")
    if c.t > ts:
        c.once("jeans-fall", "whoosh")
        k = ease((c.t - ts) / 0.3)
        rest = ant_top - 70
        y = -250 + (rest + 250) * k
        if k < 1:
            for i in range(7):
                c.d.line([(610 + i * 46, y - 420), (610 + i * 46, y - 220)], fill=INK, width=5)
        land = ts + 0.3
        if c.t > land:
            c.once("jeans-land", "splat")
            c.flash("jeans-land")
            if c.t - land < 0.7:
                dust(c.d, 730, base - 30, ease((c.t - land) / 0.7))
            p = math.exp(-(c.t - land) / 0.35)
            c.camera(zoom=1 + 0.28 * p, focus=(540 + 190 * p, 520 + 300 * p))
        sq = clamp((c.t - land) / 0.15) * (1 - clamp((c.t - land - 0.3) / 0.3))
        jeans(c.d, 730, y, sq)
    pop(c, "5 : 1", 540, 300, 170, at=c.cue("win"), col=RED, face=BRUSH)


def quit(c):
    s = c.state
    m = s.setdefault("march", March(36, ANT, 640, 170, direction=-1))
    def suitcase(x, y, i):
        c.d.rectangle([x + 2, y - 34, x + 26, y - 14], fill=(150, 95, 50), outline=INK, width=3)
    m.draw(c.img, c.t, extra=suitcase)
    if m.leader > -150:
        bubble(c.d, m.leader + 110, 75, "we quit.", 56)
    pop(c, "with no ants...", 540, 330, 100)
    checklist(c, [("dig the soil", c.cue("digs")), ("spread the seeds", c.cue("spreads")),
                  ("clean the forest", c.cue("cleans"))], x=160, y=500, gap=170, size=84)


def big_ant(d, cx, cy, k):
    for sg in (-1, 1):
        for j, (ax, ay) in enumerate(((150, -40), (170, 40), (150, 130))):
            y0 = cy - 120 * k + j * 50 * k
            wline(d, [(cx, y0), (cx + sg * ax * 0.6 * k, y0 + ay * 0.4 * k), (cx + sg * ax * k, y0 + ay * k)], w=11, key=f"leg{sg}{j}")
        wline(d, [(cx + sg * 20 * k, cy - 280 * k), (cx + sg * 70 * k, cy - 360 * k), (cx + sg * 110 * k, cy - 350 * k)], w=10, key=f"ant{sg}")
    wblob(d, cx, cy + 40 * k, 95 * k, 130 * k, fill=BROWN, w=10, key="abd")
    wblob(d, cx, cy - 110 * k, 50 * k, 60 * k, fill=BROWN, w=10, key="thx")
    wblob(d, cx, cy - 230 * k, 80 * k, 72 * k, fill=BROWN, w=10, key="hd")
    for sg in (-1, 1):
        ex, ey = cx + sg * 30 * k, cy - 245 * k
        wblob(d, ex, ey, 22 * k, 22 * k, fill=WHITE, w=5, key=f"ey{sg}", off=(0, 0))
        d.ellipse([ex - 8 * k + 6, ey - 2, ex + 8 * k + 6, ey + 14 * k], fill=INK)
    wline(d, [(cx - 30 * k, cy - 200 * k), (cx, cy - 190 * k), (cx + 30 * k, cy - 202 * k)], w=7, key="smirk")
    crown(d, cx, cy - 320 * k, k)


def win(c):
    rays(c.d, 540, 620, c.t)
    p = back(c.t / 0.4)
    if p > 0.05:
        big_ant(c.d, 540, 700, p)
        for i, (sx, sy) in enumerate(((300, 360), (780, 330), (260, 760), (820, 720), (680, 250), (380, 560))):
            sparkle(c.d, sx, sy, 22 + 26 * (0.5 + 0.5 * math.sin(c.t * 7 + i * 1.7)), f"sp{i}")
    pop(c, "ants win.", 540, 75, 160, at=0.3, col=RED, face=BRUSH, sfx="fanfare")
    stamp(c, "THEY WERE JUST LETTING US STAY", 540, 960, 62, at=c.cue("They"), ang=-4)
    c.camera(zoom=1 + 0.06 * ease(c.t / c.T))


def cta(c):
    c.state.setdefault("ants", Wander(110, ANT, seed=9)).draw(c.img)
    wrect(c.d, 110, 150, 970, 850, fill=WHITE, w=10, key="ctabox", off=(0, 0))
    pop(c, "what should we", 540, 300, 104)
    pop(c, "simulate next?", 540, 440, 150, at=0.25, col=RED, face=BRUSH)
    pop(c, "comment below", 540, 610, 90, at=0.5, sfx=None)
    y = 690 + 14 * math.sin(c.t * 8)
    arrow(c.d, 540, y, 540, y + 80, w=10, col=INK, key="cta")


def thumbnail(c):
    """The thumbnail still: Kevin, huge, mid-panic, as the swarm buries him. No text (the headline is added on top)."""
    s = c.state
    k = s.setdefault("kevin", StickPerson(540, 250, 1.3, "kevin"))
    sw = s.setdefault("swarm", Swarm(ANT, k.targets(1400, seed=5, arms="up"), start=0.0, end=2.3, speed=(9, 15), seed=6))
    speedlines(c.d, 540, 500, 380, 1100, 50, "thspeed", w=7)
    k.draw(c.d, mood="panic", arms="up", t=0.3)
    sw.draw(c.img, c.t)
    wblob(c.d, 540, 250, 107, 99, fill=WHITE, w=13, key="thhead", off=(0, 0))
    for i, (ex, ey) in enumerate(((504, 228), (574, 222))):
        wblob(c.d, ex, ey, 31, 31, fill=WHITE, w=8, key=f"thE{i}", off=(0, 0))
        c.d.ellipse([ex - 5, ey - 5, ex + 5, ey + 5], fill=INK)
    wblob(c.d, 540, 300, 21, 26, fill=INK, w=6, key="thM", off=(0, 0))


SCENES = {"hook": hook, "count": count, "kitchen": kitchen, "kevin": kevin,
          "twist": twist, "quit": quit, "win": win, "cta": cta}
