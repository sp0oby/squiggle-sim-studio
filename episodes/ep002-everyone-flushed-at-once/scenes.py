"""ep002: What if everyone on Earth flushed their toilet at once?

Set pieces (rotated away from ep001's swarm-on-Kevin): a giant flushing toilet, a toilet grid + rising water,
Niagara Falls crammed down a manhole, a pressure gauge + Kevin's dead shower, a water-hammer pipe network,
a hockey TV that turns into a spiking water chart (with a real March of bathroom runners), a rotating globe of
separate city pipe loops, and soap bubbles for the CTA.
"""
from engine.kit import *

PORCELAIN = (236, 243, 250)
WATER = (120, 185, 245)
DEEP = (60, 120, 200)
PIPE = (170, 180, 192)
BUBBLE = (110, 160, 215)


# ------------------------------------------------------------------ sprites
def toilet_side(d, cx, cy, L, var):
    """A tiny side-view toilet, facing right."""
    w = max(3, int(L * 0.05))
    wrect(d, cx - L * 0.46, cy - L * 0.48, cx - L * 0.16, cy + L * 0.02, fill=PORCELAIN, w=w, key=f"tt{var}", off=(4, 3))
    wpoly(d, [(cx - L * 0.22, cy - L * 0.04), (cx + L * 0.46, cy - L * 0.04), (cx + L * 0.3, cy + L * 0.24),
              (cx - L * 0.04, cy + L * 0.24)], fill=PORCELAIN, w=w, key=f"tb{var}", off=(4, 3))
    wrect(d, cx + L * 0.02, cy + L * 0.24, cx + L * 0.22, cy + L * 0.44, fill=PORCELAIN, w=w, key=f"tf{var}", off=(4, 3))
    wline(d, [(cx - L * 0.5, cy - L * 0.36), (cx - L * 0.58, cy - L * 0.3)], w=w, key=f"th{var}")


def runner(d, cx, cy, L, var):
    """A tiny stick person running right; the 3 boil variants are 3 running poses."""
    w = max(4, int(L * 0.07))
    hx, hy = cx + L * 0.08, cy - L * 0.34
    d.ellipse([hx - L * 0.12, hy - L * 0.12, hx + L * 0.12, hy + L * 0.12], fill=WHITE, outline=INK, width=w)
    hip = (cx - L * 0.02, cy + L * 0.12)
    d.line([(hx - L * 0.02, hy + L * 0.12), hip], fill=INK, width=w)
    sw = (-1, 0, 1)[var]
    d.line([hip, (cx - L * 0.2 * sw - L * 0.05, cy + L * 0.48)], fill=INK, width=w)
    d.line([hip, (cx + L * 0.2 * sw + L * 0.05, cy + L * 0.48)], fill=INK, width=w)
    sh = (hx - L * 0.05, hy + L * 0.22)
    d.line([sh, (sh[0] + L * 0.22 * sw + L * 0.06, sh[1] + L * 0.16)], fill=INK, width=w)
    d.line([sh, (sh[0] - L * 0.22 * sw - L * 0.06, sh[1] + L * 0.16)], fill=INK, width=w)


TOILET = make_sprite(toilet_side, 84)
TOILET_BIG = make_sprite(toilet_side, 110)
RUNNER = make_sprite(runner, 62)


# ------------------------------------------------------------------ shared drawings
def big_toilet(d, cx, cy, k=1.0, handle=0.0, swirl=None, key="bt"):
    """Front view toilet. (cx, cy) = centre of the rim. handle 0..1 = lever pressed. swirl = angle or None."""
    wrect(d, cx - 190 * k, cy - 360 * k, cx + 190 * k, cy - 120 * k, fill=PORCELAIN, w=9, key=key + "tank")
    wrect(d, cx - 215 * k, cy - 392 * k, cx + 215 * k, cy - 360 * k, fill=PORCELAIN, w=9, key=key + "lid")
    hx, hy = cx - 150 * k, cy - 310 * k
    wline(d, [(hx, hy), (hx + 75 * k, hy + 40 * k * handle - 6 * k)], w=13 * k, key=key + "hand")
    wpoly(d, [(cx - 245 * k, cy - 20 * k), (cx + 245 * k, cy - 20 * k), (cx + 140 * k, cy + 170 * k),
              (cx - 140 * k, cy + 170 * k)], fill=PORCELAIN, w=9, key=key + "bowl")
    wrect(d, cx - 105 * k, cy + 170 * k, cx + 105 * k, cy + 300 * k, fill=PORCELAIN, w=9, key=key + "ped")
    wblob(d, cx, cy - 40 * k, 255 * k, 88 * k, fill=PORCELAIN, w=9, key=key + "rim", off=(0, 0))
    wblob(d, cx, cy - 40 * k, 190 * k, 56 * k, fill=WATER, w=6, key=key + "wat", off=(4, 3))
    if swirl is not None:
        for arm in range(3):
            pts = []
            for i in range(26):
                u = i / 25
                a = swirl + arm * 2.09 + u * 5.0
                r = 1 - u * 0.92
                pts.append((cx + 170 * k * r * math.cos(a), cy - 40 * k + 48 * k * r * math.sin(a)))
            wline(d, pts, w=6 * k, col=DEEP, key=f"{key}sw{arm}", amp=1.5)


def water_body(d, top, t, x0=-40, x1=1120, bottom=1080, amp=14, key="wb", col=WATER):
    pts = [(x, top + amp * math.sin(x / 70 + t * 5)) for x in range(x0, x1 + 1, 30)]
    d.polygon(pts + [(x1, bottom), (x0, bottom)], fill=col)
    wline(d, pts, w=7, col=DEEP, key=key, amp=2)


def soap(d, x, y, r, key):
    wblob(d, x, y, r, r, fill=WHITE, w=4, key=key, off=(0, 0), col=BUBBLE)
    d.arc([x - r * 0.6, y - r * 0.6, x + r * 0.3, y + r * 0.3], 190, 260, fill=BUBBLE, width=3)


SOAP_SPOTS = [(-60, -70, 34), (-10, -88, 40), (45, -78, 36), (88, -50, 28), (-92, -36, 26), (20, -110, 26),
              (-40, 160, 30), (20, 190, 26), (-20, 225, 22)]


def shower(c, s, kx=540, ky=360, flow=1.0, mood="calm", tag=True, key="sh"):
    """Kevin in a shower stall. flow 0..1 controls how much water comes out."""
    d = c.d
    for i in range(8):     # tiles
        d.line([(110 + i * 120, 40), (110 + i * 120, 760)], fill=LIGHT, width=4)
    for j in range(7):
        d.line([(110, 40 + j * 120), (950, 40 + j * 120)], fill=LIGHT, width=4)
    wline(d, [(800, 30), (800, 120), (690, 120)], w=16, col=INK, key=key + "pipe")
    wline(d, [(800, 30), (800, 120), (690, 120)], w=8, col=PIPE, key=key + "pipe2", amp=1)
    hx, hy = 650, 140
    wpoly(d, [(hx - 60, hy - 30), (hx + 40, hy - 30), (hx + 70, hy + 30), (hx - 90, hy + 30)], fill=GREY, w=7, key=key + "head")
    # drops: a real little particle rain, thinned by flow
    drops = s.setdefault(key + "drops", [])
    rng = s.setdefault(key + "rng", np.random.default_rng(5))
    n_new = int(round(6 * flow + (0.06 if flow < 0.02 else 0) * 0))
    for _ in range(n_new):
        drops.append([hx + rng.uniform(-80, 60), hy + 40, rng.uniform(-3, 1)])
    if flow < 0.05 and s.get(key + "drip", -9) < c.t - 0.7:   # one sad drip
        s[key + "drip"] = c.t
        drops.append([hx - 10, hy + 40, 0.0])
    keep = []
    for p in drops:
        p[0] += p[2]
        p[1] += 26
        if p[1] < 760:
            keep.append(p)
            d.line([(p[0], p[1]), (p[0] + p[2], p[1] + 20)], fill=SKY, width=6)
    s[key + "drops"] = keep
    k = s.setdefault(key + "kev", StickPerson(kx, ky, 0.8, "kevin"))
    k.draw(d, mood=mood, arms="down", t=c.t)
    for i, (dx, dy, r) in enumerate(SOAP_SPOTS):
        bob = 3 * math.sin(c.t * 3 + i)
        soap(d, kx + dx, ky + dy + bob, r, f"{key}soap{i}")
    wrect(d, 130, 730, 950, 900, fill=WHITE, w=10, key=key + "tub")
    wline(d, [(160, 765), (920, 765)], w=5, col=LIGHT, key=key + "tubl")
    if tag:
        text(d, 870, 300, "kevin", 70, RED)
        arrow(d, 830, 330, kx + 80, ky - 20, w=7, col=RED, key=key + "tag", head=30)


# ------------------------------------------------------------------ scenes
def hook(c):
    tf = c.cue("flushed")
    if c.t > tf:
        speedlines(c.d, 540, 690, 400, 900, 44, "hk")
        c.d.rectangle([0, 0, 1080, 370], fill=WHITE)
        c.d.rectangle([0, 935, 1080, 1040], fill=WHITE)
    pop(c, "what if all 8 billion", 540, 115, 84)
    pop(c, "people on earth", 540, 200, 84, at=c.cue("people"), sfx=None)
    pressed = c.t > tf
    big_toilet(c.d, 540, 690, 0.8, handle=c.at(tf, 0.15), swirl=(c.t - tf) * 9 if pressed else None)
    if pressed:
        c.once("flush", "whoosh")
        c.flash("flush", (150, 200, 255))
        p = math.exp(-(c.t - tf) / 0.35)
        c.camera(zoom=1 + 0.06 * p, focus=(540, 535))
        for i in range(10):   # splash droplets flying out
            a = -math.pi * (0.1 + 0.8 * i / 9)
            g = (c.t - tf) * 1.6
            if g < 1.3:
                x = 540 + math.cos(a) * 420 * g
                y = 660 + math.sin(a) * 300 * g + 260 * g * g
                wblob(c.d, x, y, 16, 22, fill=WATER, w=4, key=f"hd{i}", off=(0, 0))
    pop(c, "FLUSHED", 540, 310, 130, at=tf, col=RED, face=BRUSH, sfx=None)
    pop(c, "in the same second?", 540, 985, 80, at=c.cue("exact"))


def count(c):
    t6, tx, tn = c.cue("six"), c.cue("Times"), c.cue("nearly")
    big = c.t < tx
    if big:   # one toilet, one flush
        big_toilet(c.d, 540, 430 + 6 * math.sin(c.t * 4), 0.6, handle=c.at(t6 - 0.6, 0.15),
                   swirl=(c.t - t6 + 0.6) * 8 if c.t > t6 - 0.6 else None, key="ct")
        if c.t > t6 - 0.6:
            c.once("cflush", "whoosh")
        pop(c, "1 flush =", 540, 120, 100, at=0.2)
        pop(c, "about 6 liters", 540, 640, 120, at=t6, col=RED, face=BRUSH)
        if c.t > t6:
            for i in range(6):   # six litre jugs pop in one by one
                q = back((c.t - t6 - i * 0.1) / 0.25)
                if q > 0.05:
                    x = 225 + i * 126
                    wrect(c.d, x - 38 * q, 790 - 60 * q, x + 38 * q, 840, fill=WATER, w=6, key=f"jug{i}")
                    text(c.d, x, 815, "1L", 44 * q)
    else:     # the toilet grid fills up: everybody
        n = int(clamp((c.t - tx) / 1.6) * 40)
        if n < 40:
            c.once("grid", "ticks", dur=1.6)
        for i in range(n):
            r, q = divmod(i, 8)
            put(c.img, TOILET, 120 + q * 120, 80 + r * 88 + 3 * math.sin(c.t * 8 + i))
        te8, tl2 = c.cue("eight"), c.cue("liters", nth=1)
        pop(c, "x 8.2 billion people", 540, 560, 96, at=te8)
        counter(c, 540, 700, 49_200_000_000, at=te8 + 0.2, dur=tl2 - te8 - 0.2, size=130, col=DEEP)
        pop(c, "liters, flushed", 540, 815, 80, at=tl2, sfx=None)
        lvl = 1040 - 140 * ease((c.t - tx) / (c.T - tx))
        water_body(c.d, lvl, c.t, key="cw")
        c.camera(zoom=1 + 0.08 * ease((c.t - tn) / 1.5), focus=(540, 650))


def niagara(c):
    tn, th, ts, to = c.cue("Niagara"), c.cue("hours"), c.cue("sewers"), c.cue("one")
    d = c.d
    pop(c, "= niagara falls", 540, 150, 96, at=tn - 0.2, col=DEEP, face=BRUSH)
    # the falls: cliff on the left, water pouring off it
    sq = ease((c.t - ts + 0.6) / 0.6)            # the falls bend toward the manhole
    wpoly(d, [(40, 300), (420, 300), (420, 1000), (40, 1000)], fill=(150, 110, 75), w=9, key="cliff")
    wline(d, [(40, 300), (430, 296)], w=14, col=GREEN, key="grass")
    lip_x, base_y = 420, 960
    land_x = lerp(560, 560, sq)
    for i in range(7):
        x0 = lip_x - 120 + i * 22
        pts = []
        for j in range(12):
            u = j / 11
            x = lerp(x0, land_x - 60 + i * 20 * (1 - sq * 0.6), u ** 0.6) + 30 * u * (1 - u)
            y = 300 + (base_y - 300) * u
            pts.append((x, y))
        wline(d, pts, w=22, col=WATER, key=f"fall{i}", amp=6)
    for i in range(16):   # streaks scrolling down the falls
        u = ((c.t * 1.6 + i / 16) % 1.0)
        x = lerp(lip_x - 60, land_x, u ** 0.6) + (i % 4 - 1.5) * 26
        y = 300 + (base_y - 300) * u
        d.line([(x, y), (x + 6, y + 40)], fill=WHITE, width=5)
    # 5 hours on a spinning clock
    cx, cy = 790, 400
    wblob(d, cx, cy, 150, 150, fill=WHITE, w=10, key="clk", off=(0, 0))
    for i in range(12):
        a = i * math.pi / 6
        d.line([(cx + 125 * math.cos(a), cy + 125 * math.sin(a)), (cx + 140 * math.cos(a), cy + 140 * math.sin(a))], fill=INK, width=6)
    spin = clamp((c.t - tn) / (th - tn + 0.3))
    a_m = -math.pi / 2 + spin * 5 * 2 * math.pi
    a_h = -math.pi / 2 + spin * 5 * math.pi / 6
    wline(d, [(cx, cy), (cx + 115 * math.cos(a_m), cy + 115 * math.sin(a_m))], w=8, key="mh")
    wline(d, [(cx, cy), (cx + 70 * math.cos(a_h), cy + 70 * math.sin(a_h))], w=12, col=RED, key="hh")
    pop(c, "x 5 hours", 790, 620, 100, at=c.cue("five"))
    # the manhole
    mx, my = 610, 965
    d.ellipse([mx - 150, my - 38, mx + 150, my + 38], fill=INK)
    if c.t > ts:
        c.once("sewer", None)
        g = c.t - ts
        # the cover flies off, spinning
        lx, ly = mx + 260 * g, my - 700 * g + 900 * g * g
        if ly < 1100:
            w = 140 * abs(math.cos(g * 10))
            wblob(d, lx, ly, max(10, w), 36, fill=GREY, w=7, key="cover", off=(0, 0))
        boom(c, mx, my - 20, 120, at=ts, flash=(120, 180, 255))
    else:
        wblob(d, mx, my - 6, 150, 34, fill=GREY, w=7, key="cover0", off=(0, 0))
        text(d, mx, my - 6, "sewer", 46, WHITE)
    stamp(c, "IN 1 SECOND", 760, 790, 80, at=to, ang=-8)
    if c.t > ts:
        p = math.exp(-(c.t - ts) / 0.4)
        c.camera(zoom=1 + 0.12 * p, focus=(560, 540))


def gauge(d, cx, cy, r, p, t):
    wblob(d, cx, cy, r, r, fill=WHITE, w=12, key="g", off=(0, 0))
    for i in range(11):
        a = math.radians(225 - 27 * i)
        d.line([(cx + (r - 50) * math.cos(a), cy - (r - 50) * math.sin(a)), (cx + (r - 18) * math.cos(a), cy - (r - 18) * math.sin(a))],
               fill=INK if i < 8 else RED, width=8)
    text(d, cx - r * 0.36, cy + r * 0.5, "low", 54)
    text(d, cx + r * 0.36, cy + r * 0.5, "high", 54, RED)
    a = math.radians(225 - 270 * p)
    wline(d, [(cx, cy), (cx + (r - 70) * math.cos(a), cy - (r - 70) * math.sin(a))], w=14, col=RED, key="needle")
    wblob(d, cx, cy, 26, 26, fill=INK, w=6, key="hub", off=(0, 0))


def kevin(c):
    tk, tr, tdr = c.cue("Kevin"), c.cue("refill"), c.cue("drops")
    if c.t < tk - 0.1:
        pop(c, "8 billion tanks refill", 540, 70, 92)
        pop(c, "water pressure", 540, 170, 84, at=c.cue("water") - 0.1, sfx=None)
        # needle: high, wobbles as tanks drink, then collapses on "drops"
        p = 0.85 - 0.15 * clamp((c.t - tr) / 1.5) + 0.04 * math.sin(c.t * 30) * (c.t > tr)
        if c.t > tdr:
            p = lerp(p, 0.02, ease((c.t - tdr) / 0.25))
            c.once("gdrop", "bonk")
        gauge(c.d, 540, 600, 290, p, c.t)
        # tiny tanks around the gauge, slurping
        for i, (x, y) in enumerate(((140, 330), (940, 330), (140, 900), (940, 900))):
            put(c.img, TOILET, x, y + 6 * math.sin(c.t * 9 + i), 1 if x < 540 else -1, 0)
        if c.t > tdr:
            p2 = math.exp(-(c.t - tdr) / 0.3)
            c.camera(zoom=1.05 + 0.15 * p2, focus=(540, 620))
    else:
        c.once("cut", "whoosh")
        tn = c.cue("Kevin", nth=1)
        flow = 1 - clamp((c.t - tk - 0.3) / (tn - tk))
        tst = c.cue("standing")
        shower(c, c.state, flow=flow, mood="happy" if flow > 0.5 else "calm", tag=c.t < tst, key="ks")
        if c.t > tst:   # one big sad last drip: swells under the showerhead, then lets go
            g = c.t - tst
            if g < 0.45:
                r = 8 + 14 * ease(g / 0.45)
                dx, dy = 590, 182 + r
            else:
                r = 22
                dx, dy = 590, 204 + 500 * (g - 0.45) ** 2
            if dy < 262:
                wpoly(c.d, [(dx, dy - r * 2.0), (dx + r, dy), (dx - r, dy)], fill=SKY, w=0, key="sdt")
                wblob(c.d, dx, dy, r, r, fill=SKY, w=5, key="sdrip", off=(0, 0), col=DEEP)
            else:
                c.once("plip", "pop")
                text(c.d, 680, 250, "plip.", 54, DEEP)
        stamp(c, "PRESSURE: 0", 610, 812, 60, at=tst + 0.1, ang=-4, sfx=None)
        if flow > 0.5:
            for i in range(3):   # he was singing
                y = 230 - ((c.t * 60 + i * 40) % 120)
                x = 400 - i * 45
                c.d.ellipse([x - 16, y - 11, x + 16, y + 11], fill=INK)
                c.d.line([(x + 14, y), (x + 14, y - 55), (x + 34, y - 40)], fill=INK, width=6)
        z = ease((c.t - tn) / (c.T - tn))
        c.camera(zoom=1 + 0.15 * z, focus=(540, 470))
        stamp(c, "SOAPY.", 390, 600, 120, at=c.cue("Soapy"), ang=-10)


def tank_cut(d, p, snapped, t):
    """Cross-section of a toilet tank filling up. p 0..1 water level."""
    x0, y0, x1, y1 = 260, 230, 820, 820
    lvl = y1 - (y1 - y0 - 120) * p
    water_body(d, lvl, t, x0=x0 + 6, x1=x1 - 6, bottom=y1, amp=6 * (1 - p * 0.7), key="tw")
    wrect(d, x0, y0, x1, y1, w=12, key="tank")
    # fill valve on the left, float arm to the right
    vx = x0 + 90
    wrect(d, vx - 25, y0 + 120, vx + 25, y1, fill=PIPE, w=8, key="valve")
    fy = lvl - 20
    wline(d, [(vx + 20, y0 + 130), (vx + 230, fy)], w=9, key="arm")
    wblob(d, vx + 260, fy, 50, 42, fill=ORANGE, w=8, key="float")
    if not snapped:
        for i in range(4):
            y = y0 + 150 + ((t * 600 + i * 60) % 240)
            if y < lvl:
                d.line([(vx, y), (vx, y + 30)], fill=SKY, width=10)


def pipes(d, shake, t, key="pp", jump=0.0):
    runs = [[(40, 560), (1040, 560)], [(40, 880), (1040, 880)], [(200, 560), (200, 300), (420, 300), (420, 560)],
            [(660, 560), (660, 300), (880, 300), (880, 560)], [(320, 880), (320, 560)], [(760, 880), (760, 560)],
            [(540, 300), (540, 250)]]
    for i, run in enumerate(runs):
        ox = shake * math.sin(t * 70 + i * 1.7)
        oy = shake * math.cos(t * 61 + i * 2.3) - jump * (0.6 + 0.4 * math.sin(i * 2.1))
        pts = [(x + ox, y + oy) for x, y in run]
        wline(d, pts, w=40, col=INK, key=f"{key}o{i}", amp=2)
        wline(d, pts, w=24, col=PIPE, key=f"{key}i{i}", amp=1)
    for i, (x, y) in enumerate(((200, 560), (420, 560), (660, 560), (880, 560), (320, 880), (760, 880), (320, 560), (760, 560))):
        ox = shake * math.sin(t * 70 + i)
        oy = -jump * (0.6 + 0.4 * math.sin(i * 1.3))
        wrect(d, x - 30 + ox, y - 30 + oy, x + 30 + ox, y + 30 + oy, fill=GREY, w=6, key=f"{key}j{i}")


def hammer_tool(d, px, py, a):
    def R(dx, dy):
        return (px + dx * math.cos(a) - dy * math.sin(a), py + dx * math.sin(a) + dy * math.cos(a))
    wpoly(d, [R(0, -22), R(-420, -22), R(-420, 22), R(0, 22)], fill=BROWN, w=8, key="hhandle")
    wpoly(d, [R(-380, -110), R(-500, -110), R(-500, 100), R(-380, 100)], fill=GREY, w=9, key="hhead")


def hammer(c):
    ts, tp, th, tb = c.cue("snaps"), c.cue("Plumbers"), c.cue("hammer"), c.cue("bang")
    te, tpi = c.cue("Every", nth=1), c.cue("pipe")
    if c.t < tp - 0.1:
        pop(c, "every tank fills up...", 540, 80, 96)
        p = clamp(c.t / ts)
        snapped = c.t > ts + 0.15
        tank_cut(c.d, p, snapped, c.t)
        if snapped:
            c.once("snap", "thud")
            starburst(c.d, 350, 330, 110, back((c.t - ts - 0.15) / 0.2), key="snapb")
            text(c.d, 350, 330, "SNAP", 70, RED, BRUSH)
            pop(c, "x 8 billion. same moment.", 540, 930, 80, at=ts + 0.5, col=RED)
    else:
        shake, jump = 0, 0.0
        if c.t > te:
            shake = 4 + 14 * clamp((c.t - te) / (tb - te))
            jump = 22 * abs(math.sin((c.t - te) * 11)) * clamp((c.t - te) / (tb - te))   # pipes hop and rattle
        if c.t > tb:
            shake = 26 * math.exp(-(c.t - tb) / 0.4) + 6
            jump = 60 * math.exp(-(c.t - tb) / 0.25)
        if c.t > tb:
            speedlines(c.d, 540, 720, 280, 470, 40, "hb")   # behind everything, clear of the title
        pipes(c.d, shake, c.t, jump=jump)
        # title stacked top-left, clear of the hammer's swing on the right
        pop(c, "water", 250, 110, 120, at=th - 0.1, col=RED, face=BRUSH, sfx=None)
        pop(c, "hammer", 270, 215, 120, at=th - 0.05, col=RED, face=BRUSH, sfx=None)
        # the cartoon hammer swings down onto the main pipe, then recoils off stage right
        g = clamp((c.t - (th - 0.35)) / 0.35)
        if th - 0.6 < c.t < th + 0.9:
            a = 1.25 * (1 - g ** 2) if c.t < th + 0.4 else 0.9 * ease((c.t - th - 0.4) / 0.5)
            hammer_tool(c.d, 1020 + 700 * ease((c.t - th - 0.4) / 0.5) * (c.t > th + 0.4), 430, a)
        if c.t > th:
            c.once("whack", "thud")
            if c.t - th < 0.5:
                dust(c.d, 580, 540, ease((c.t - th) / 0.5), key="hd")
        if c.t > te:   # bangs popping along the pipes, all well inside the stage
            for i, (x, y) in enumerate(((200, 430), (880, 430), (320, 720), (760, 720), (540, 880), (540, 560))):
                at = te + i * (tb - te) / 6
                if c.t > at and c.t - at < 0.45:
                    c.once(f"pb{i}", None)
                    starburst(c.d, x, y, 70, back((c.t - at) / 0.15), key=f"pb{i}")
        stamp(c, "PIPES: ANGRY", 730, 165, 56, at=tpi + 0.1, ang=-6, sfx=None)
        if c.t > tb:   # the big centred BANG (short thud so it clears before the next line)
            if c.once("bang", "thud"):
                c.flash("bang", (255, 80, 60))
            starburst(c.d, 540, 720, 240, back((c.t - tb) / 0.3), key="bangb")
        if c.t > tb:
            text(c.d, 540, 720, "BANG!", 130, RED, BRUSH)
            c.camera(zoom=1 + 0.08 * math.exp(-(c.t - tb) / 0.3), focus=(540, 525))
        elif c.t > te:
            c.camera(zoom=1 + 0.03 * ease((c.t - te) / (tb - te)), focus=(540, 525))


def tv_hockey(d, t):
    wrect(d, 210, 260, 870, 660, fill=(70, 70, 80), w=12, key="tv")
    wblob(d, 540, 460, 290, 165, fill=WHITE, w=7, key="rink", off=(0, 0))
    d.line([(540, 300), (540, 620)], fill=RED, width=8)
    for x in (440, 640):
        d.line([(x, 305), (x, 615)], fill=BLUE, width=6)
    px = 540 + 200 * math.sin(t * 2.3)
    py = 460 + 80 * math.sin(t * 3.7)
    d.ellipse([px - 12, py - 7, px + 12, py + 7], fill=INK)
    for i, (sx, col) in enumerate(((-1, RED), (1, BLUE))):
        x = px + sx * (60 + 20 * math.sin(t * 5 + i))
        y = py - 40
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=col, outline=INK, width=4)
        d.line([(x, y + 16), (x, y + 56)], fill=INK, width=6)
        d.line([(x, y + 30), (x - sx * 34, y + 60), (x - sx * 50, y + 58)], fill=BROWN, width=6)
    wline(d, [(400, 660), (360, 720)], w=9, key="tvl1")
    wline(d, [(680, 660), (720, 720)], w=9, key="tvl2")


def twist(c):
    tsp, tbr, tco = c.cue("spiked"), c.cue("break"), c.cue("company")
    pop(c, "the twist:", 540, 60, 120, at=c.cue("twist") - 0.1, col=RED, face=BRUSH)
    d = c.d
    if c.t < tsp - 0.2:
        pop(c, "a real city tested it", 540, 180, 84, at=c.cue("city") - 0.05)
        tv_hockey(d, c.t)
        pop(c, "2010 hockey final", 540, 795, 96, at=c.cue("twenty"))
        # the houses of the city, windows glowing blue (TVs on)
        for i in range(6):
            x = 90 + i * 180
            wrect(d, x - 60, 920, x + 60, 1010, fill=TAN, w=6, key=f"hs{i}")
            wpoly(d, [(x - 75, 925), (x, 875), (x + 75, 925)], fill=BROWN, w=6, key=f"rf{i}")
            on = 0.5 + 0.5 * math.sin(c.t * 9 + i)
            d.rectangle([x - 25, 945, x + 25, 985], fill=(int(120 + 100 * on), int(170 + 60 * on), 255), outline=INK, width=4)
        z = ease(c.t / (tsp - 0.2))
        c.camera(zoom=1 + 0.06 * z)
    else:
        # chart of city water use, drawn live as the game goes on
        x0, x1, base, top = 130, 960, 690, 250
        text(d, 540, 175, "city water use", 72, DEEP)
        wline(d, [(x0, top - 20), (x0, base + 10), (x1 + 20, base + 10)], w=8, key="axes")
        text(d, 540, 760, "the game  ->", 52, GREY)
        spikes = [(360, 300), (600, 290), (850, 265)]
        times = [tsp, tbr, tbr + 0.95]
        xp = float(np.interp(c.t, [tsp - 0.2] + times + [times[-1] + 0.6], [x0, 360, 600, 850, x1]))
        pts = []
        for x in range(x0, int(xp) + 1, 8):
            y = base - 70 - 10 * math.sin(x / 23)
            for sx, sy in spikes:
                y -= (base - 70 - sy) * math.exp(-((x - sx) / 22) ** 2)
            pts.append((x, y))
        if len(pts) > 1:
            wline(d, pts, w=9, col=DEEP, key="chart", amp=1.5)
            put(c.img, RUNNER, pts[-1][0], pts[-1][1] - 40)
        for i, ((sx, sy), when, lab) in enumerate(zip(spikes, times, ("break 1", "break 2", "game over"))):
            if c.t > when:
                c.once(f"spk{i}", "ding")
                k = back((c.t - when) / 0.25)
                text(d, sx, sy - 45, lab, 52 * k, RED)
        # the bathroom runners: a real column of people sprinting to one toilet
        m = c.state.setdefault("run", March(11, RUNNER, -40, 900, gap=60, speed=22, direction=1))
        if tsp < c.t < c.cue("saw"):
            put(c.img, TOILET_BIG, 980, 890, -1, 0)
            def gone(x, y, i):
                pass
            for i in range(len(m.x)):
                if m.x[i] > 950:
                    m.x[i] = -9999   # in the toilet, out of the picture
            m.draw(c.img, c.t, extra=gone)
        stamp(c, "BATHROOM BREAK DETECTED", 540, 890, 74, at=c.cue("saw"), ang=-6)
        c.camera(zoom=1.02 + 0.06 * ease((c.t - tco) / 2), focus=(540, 520))


def globe(c, t, n_cities):
    d = c.d
    cx, cy, R = 540, 560, 320
    wblob(d, cx, cy, R, R, fill=(140, 200, 250), w=10, key="globe", off=(0, 0))
    conts = [(0.0, -120, 120, 90), (1.4, 60, 90, 130), (2.6, -40, 140, 80), (3.9, 150, 80, 60), (5.0, -180, 100, 50)]
    cities = []
    for i, (lon, lat, rw, rh) in enumerate(conts):
        a = lon + t * 0.5
        s = math.sin(a)
        if math.cos(a) < 0.05:
            continue        # on the far side
        x = cx + s * (R - 40)
        f = math.cos(a)
        wblob(d, x, cy + lat, rw * f, rh, fill=GREEN, w=6, key=f"ct{i}", off=(4, 3))
        for j in range(3):
            cities.append((x + (j - 1) * rw * f * 0.5, cy + lat + (j % 2) * 30 - 10, i * 3 + j))
    for x, y, idx in cities:
        if idx < n_cities:
            r = 26 + 4 * math.sin(t * 6 + idx)
            wblob(d, x, y, r, r, w=5, col=DEEP, key=f"loop{idx}", off=(0, 0))
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=RED, outline=INK, width=3)


def kicker(c):
    tf, te, tht, tw, tx = c.cue("system"), c.cue("city"), c.cue("halftime"), c.cue("We"), c.cue("Except")
    d = c.d
    if c.t < te - 0.1:
        boss = c.state.setdefault("boss", StickPerson(300, 330, 0.75, "utility"))
        boss.draw(d, mood="smug", arms="point", t=c.t)
        wblob(d, 300, 290, 92, 50, fill=YEL, w=7, key="hat")      # hard hat
        wline(d, [(200, 300), (400, 300)], w=8, key="brim")
        text(d, 300, 120, "the water company", 64)
        g = clamp((c.t - 0.5) / 0.5)
        if g > 0:
            c.once("tick", "ding")
            pts = [(640, 470), (720, 560), (900, 330)]
            seg = pts[:2] if g < 0.4 else pts
            wline(d, seg, w=26, col=GREEN, key="bigtick")
        stamp(c, "SYSTEM: FINE", 540, 880, 120, at=tf, ang=-6)
    elif c.t < tx - 0.1:
        c.once("globe", "whoosh")
        n = int(clamp((c.t - te) / 1.8) * 15)
        globe(c, c.t, n)
        pop(c, "every city: its own pipes", 540, 110, 84, at=te + 0.2)
        if c.t > tht:
            c.once("ref", None)   # silent: any sound here sits on the voice
        stamp(c, "1 GIANT HALFTIME", 540, 950, 104, at=tht, ang=-5, sfx=None)   # the whistle is the hit
        if c.t > tw:
            for i, (sx, sy) in enumerate(((180, 300), (900, 290), (160, 800), (920, 780))):
                sparkle(d, sx, sy, 24 + 22 * (0.5 + 0.5 * math.sin(c.t * 8 + i * 1.6)), f"gs{i}")
        z = ease((c.t - te) / (tht - te))
        c.camera(zoom=1 + 0.08 * z, focus=(540, 560))
    else:
        c.once("cut2", "whoosh")
        shower(c, c.state, flow=0.0, mood="calm", tag=False, key="ks2")
        pop(c, "except kevin.", 375, 78, 76, at=tx, col=INK)
        stamp(c, "STILL SOAPY.", 540, 805, 88, at=c.cue("Still"), ang=-6)   # over the tub, below Kevin
        z = ease((c.t - tx) / (c.T - tx))
        c.camera(zoom=1 + 0.1 * z, focus=(540, 470))


def cta(c):
    s = c.state
    b = s.setdefault("bubbles", None)
    if b is None:
        g = np.random.default_rng(12)
        b = s["bubbles"] = np.column_stack([g.uniform(60, 1020, 40), g.uniform(0, 1300, 40), g.uniform(16, 46, 40), g.uniform(2, 5, 40)])
    b[:, 1] -= b[:, 3]
    b[b[:, 1] < -60, 1] = 1100
    for i, (x, y, r, v) in enumerate(b):
        soap(c.d, x + 14 * math.sin(c.t * 2 + i), y, r, f"cb{i}")
    wrect(c.d, 110, 140, 970, 860, fill=WHITE, w=10, key="ctabox", off=(0, 0))
    pop(c, "what should we put", 540, 260, 96)
    pop(c, "through the", 540, 370, 96, at=0.3, sfx=None)
    pop(c, "simulator next?", 540, 510, 140, at=c.cue("simulator") - 0.1, col=RED, face=BRUSH)
    pop(c, "tell us in the comments", 540, 680, 80, at=c.cue("Tell"), sfx=None)
    y = 740 + 14 * math.sin(c.t * 8)
    arrow(c.d, 540, y, 540, y + 80, w=10, col=INK, key="cta")



def thumbnail(c):
    """The thumbnail still: one giant toilet mid-flush, a planet's worth of water blasting up out of the bowl. No text."""
    d, t = c.d, c.t
    speedlines(d, 540, 520, 330, 1000, 48, "thsp", w=7)
    big_toilet(d, 540, 790, k=0.95, handle=1.0, swirl=None, key="thbt")
    # the blast: a cone of water from the bowl to the top of the frame, covering the tank
    cone = []
    for y in range(760, -60, -40):
        u = (760 - y) / 820
        cone.append((540 - (120 + 240 * u ** 1.4) + 14 * math.sin(y / 45), y))
    cone += [(1080 - x + 14 * math.sin(y / 37), y) for x, y in reversed(cone)]
    wpoly(d, cone, fill=WATER, w=10, key="thcone", off=(0, 0), col=DEEP)
    for i in range(9):   # white streaks rushing up the blast
        x = 540 + (i - 4) * 48
        y0 = 700 - (i * 97) % 520
        wline(d, [(x + 4 * (i - 4), y0), (x + 9 * (i - 4), y0 - 170)], w=11, col=WHITE, key=f"thst{i}", amp=3)
    for i in range(12):   # big splash drops flying off the sides
        side = -1 if i % 2 else 1
        k = i // 2
        x = 540 + side * (330 + 60 * k)
        y = 90 + 95 * k + 25 * (i % 3)
        r = 34 - 3 * k
        wpoly(d, [(x - side * r * 1.6, y - r * 1.4), (x + r * 0.9, y + r * 0.2), (x - r * 0.9, y + r * 0.2)],
              fill=WATER, w=5, key=f"thdt{i}", off=(0, 0), col=DEEP)
        wblob(d, x, y + r * 0.3, r, r, fill=WATER, w=5, key=f"thd{i}", off=(0, 0), col=DEEP)
    # the flood rising around it, tiny toilets bobbing in it
    water_body(d, 975, t, amp=16, key="thfl")
    for i, x in enumerate((120, 300, 790, 970)):
        put(c.img, TOILET, x, 990 + 10 * math.sin(i * 2), 1 if i % 2 else -1, 0)
    starburst(d, 170, 640, 85, key="thb1")
    starburst(d, 915, 600, 85, key="thb2")


SCENES = {"hook": hook, "count": count, "niagara": niagara, "kevin": kevin, "hammer": hammer,
          "twist": twist, "kicker": kicker, "cta": cta}
