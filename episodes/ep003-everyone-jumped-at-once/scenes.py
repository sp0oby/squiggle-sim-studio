"""ep003: What if every human jumped at the same time?

Set pieces: a hopping crowd (ballistic hops, one per person), 70 pyramids lifting off, a day/night globe that
pushes in to a pajama bedroom, the curve of the Earth with everyone launching off it and an atom under a
magnifying glass, the landing (thud) and a sun-vs-us bar chart, a spinning globe covered in people whose pushes
cancel, and Kevin's lonely late jump in a library.
"""
from PIL import Image, ImageDraw

from engine.kit import *

COLS = (BLUE, RED, GREEN, ORANGE)


# ------------------------------------------------------------------ tiny people (sprites)
def person(d, cx, cy, L, var, col=BLUE, pose="stand"):
    """A tiny stick person drawn lying down with the head to the RIGHT (so 'facing' = head direction)."""
    r = np.random.default_rng(300 + var)
    j = lambda a: a * (1 + r.uniform(-0.1, 0.1))
    P = lambda up, side: (cx + up * L, cy + side * L)
    lw = max(3, int(L * 0.08))
    hip = P(-0.06, 0)
    for sg in (-1, 1):
        if pose == "jump":
            d.line([hip, P(-0.22, sg * j(0.17)), P(-0.42, sg * j(0.09))], fill=INK, width=lw, joint="curve")
        else:
            d.line([hip, P(-0.44, sg * j(0.13))], fill=INK, width=lw)
    d.rectangle([cx - 0.08 * L, cy - 0.1 * L, cx + 0.24 * L, cy + 0.1 * L], fill=col, outline=INK, width=max(2, lw // 2))
    for sg in (-1, 1):
        if pose == "jump":
            d.line([P(0.18, 0), P(j(0.46), sg * j(0.25))], fill=INK, width=lw)
        else:
            d.line([P(0.18, 0), P(j(-0.08), sg * j(0.2))], fill=INK, width=lw)
    d.ellipse([cx + 0.25 * L, cy - 0.13 * L, cx + 0.51 * L, cy + 0.13 * L], fill=WHITE, outline=INK, width=lw)


def people_sets(size):
    st = [make_sprite(lambda d, x, y, L, v, c=c: person(d, x, y, L, v, c, "stand"), size) for c in COLS]
    jp = [make_sprite(lambda d, x, y, L, v, c=c: person(d, x, y, L, v, c, "jump"), size) for c in COLS]
    return st, jp


STAND, JUMP = people_sets(46)
STAND_B, JUMP_B = people_sets(58)


def hop(t, t0, dur, H):
    """Height of a ballistic hop that starts at t0 and lands at t0 + dur."""
    u = (t - t0) / dur
    return H * 4 * u * (1 - u) if 0 < u < 1 else 0.0


def draw_people(img, bases, normals, heights, cols, size=46, sets=None):
    """Feet on `bases`, standing along `normals`, lifted by `heights` (px). Airborne people tuck their legs."""
    st, jp = sets or (STAND, JUMP)
    for (bx, by), (nx, ny), h, ci in zip(bases, normals, heights, cols):
        off = 0.44 * size + h
        put(img, (jp if h > 2 else st)[ci], bx + nx * off, by + ny * off, nx, ny)


# ------------------------------------------------------------------ props
CONT = ((0.0, 0.35, 0.34, 0.22), (1.4, -0.2, 0.3, 0.36), (2.6, 0.45, 0.28, 0.16),
        (3.9, 0.05, 0.36, 0.26), (5.0, -0.5, 0.2, 0.14), (0.7, -0.55, 0.18, 0.12))


def earth(d, cx, cy, r, rot=0.0, key="e"):
    """A slowly spinning doodle Earth: continents slide across and squash near the edge."""
    wblob(d, cx, cy, r, r, fill=SKY, w=0, key=key, off=(0, 0))
    for i, (lon, lat, sx, sy) in enumerate(CONT):
        a = lon + rot
        z = math.cos(a)
        if z < 0.3:
            continue
        x = cx + r * math.sin(a) * math.cos(lat)
        y = cy - r * math.sin(lat)
        wblob(d, x, y, sx * r * z, sy * r, fill=GREEN, w=5, key=f"{key}c{i}", off=(0, 0))
    wblob(d, cx, cy, r, r, w=10, key=key, off=(0, 0))


def earth_face(d, cx, cy, r, mood="bored", key="ef"):
    for i, sg in enumerate((-1, 1)):
        ex, ey = cx + sg * 0.3 * r, cy - 0.12 * r
        er = 0.15 * r if mood == "bored" else 0.19 * r
        wblob(d, ex, ey, er, er, fill=WHITE, w=7, key=f"{key}e{i}", off=(0, 0))
        d.ellipse([ex - er * 0.35, ey - er * 0.05, ex + er * 0.35, ey + er * 0.65], fill=INK)
        if mood == "bored":   # heavy lids
            d.chord([ex - er, ey - er, ex + er, ey + er], 180, 360, fill=SKY)
            wline(d, [(ex - er, ey), (ex + er, ey)], w=7, key=f"{key}l{i}")
    if mood == "bored":
        wline(d, [(cx - 0.18 * r, cy + 0.3 * r), (cx + 0.2 * r, cy + 0.28 * r)], w=8, key=key + "m")
    else:
        wblob(d, cx, cy + 0.3 * r, 0.1 * r, 0.13 * r, fill=INK, w=6, key=key + "mo", off=(0, 0))


ARC_TOP, ARC_R = 850, 1100
ARC_C = ARC_TOP + ARC_R


def arc_y(x):
    return ARC_C - math.sqrt(ARC_R ** 2 - (x - 540) ** 2)


def ground_arc(d, key="arc"):
    """The curve of the Earth across the bottom of the stage."""
    pts = [(x, arc_y(x)) for x in range(-40, 1121, 30)]
    d.polygon(pts + [(1120, 1100), (-40, 1100)], fill=SKY)
    for i, (x, y, rx, ry) in enumerate(((170, 985, 150, 42), (720, 950, 190, 50), (1000, 1020, 120, 40))):
        wblob(d, x, y, rx, ry, fill=GREEN, w=5, key=f"{key}g{i}", off=(0, 0))
    wline(d, pts, w=10, key=key)


ARC_X = np.linspace(70, 1010, 21)
ARC_B = [(x, arc_y(x)) for x in ARC_X]
ARC_N = [((x - 540) / ARC_R, (y - ARC_C) / ARC_R) for x, y in ARC_B]
ARC_COL = [i % 4 for i in range(21)]


def pyramid(d, x, y, key):
    wpoly(d, [(x - 40, y + 28), (x, y - 30), (x + 40, y + 28)], fill=TAN, w=4, key=key, off=(4, 3))


def atom(d, cx, cy, R, t, key="at"):
    for i, (dx, dy, col) in enumerate(((-9, -6, RED), (9, -4, BLUE), (0, 9, RED), (-10, 10, BLUE), (11, 11, RED))):
        wblob(d, cx + dx, cy + dy, 13, 13, fill=col, w=3, key=f"{key}n{i}", off=(0, 0))
    for k, phi in enumerate((0.0, math.pi / 3, -math.pi / 3)):
        pts = [(cx + R * math.cos(u) * math.cos(phi) - 0.33 * R * math.sin(u) * math.sin(phi),
                cy + R * math.cos(u) * math.sin(phi) + 0.33 * R * math.sin(u) * math.cos(phi))
               for u in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
        wline(d, pts, w=5, key=f"{key}o{k}", closed=True, amp=1.5)
        u = t * 3 + k * 2.1
        ex = cx + R * math.cos(u) * math.cos(phi) - 0.33 * R * math.sin(u) * math.sin(phi)
        ey = cy + R * math.cos(u) * math.sin(phi) + 0.33 * R * math.sin(u) * math.cos(phi)
        d.ellipse([ex - 11, ey - 11, ex + 11, ey + 11], fill=INK)


def alarm_clock(d, x, y, t, ringing=True, key="clk"):
    sx = 7 * math.sin(t * 70) if ringing else 0
    x += sx
    for i, sg in enumerate((-1, 1)):
        wblob(d, x + sg * 52, y - 62, 26, 20, fill=GOLD, w=5, key=f"{key}b{i}", off=(0, 0))
        wline(d, [(x + sg * 40, y + 60), (x + sg * 58, y + 88)], w=7, key=f"{key}f{i}")
    wblob(d, x, y, 78, 74, fill=RED, w=8, key=key, off=(0, 0))
    wblob(d, x, y, 58, 55, fill=WHITE, w=5, key=key + "f", off=(0, 0))
    text(d, x, y + 2, "3:00", 44)
    if ringing:
        for i, sg in enumerate((-1, 1)):
            for j in range(3):
                a = -0.6 + j * 0.6
                r0, r1 = 100, 135 + 10 * math.sin(t * 30 + j)
                wline(d, [(x + sg * r0 * math.cos(a), y + r0 * math.sin(a)), (x + sg * r1 * math.cos(a), y + r1 * math.sin(a))],
                      w=6, key=f"{key}r{i}{j}")


def sun(d, cx, cy, r, t, key="sun"):
    for i in range(12):
        a = t * 0.8 + i * math.pi / 6
        wline(d, [(cx + (r + 18) * math.cos(a), cy + (r + 18) * math.sin(a)),
                  (cx + (r + 55) * math.cos(a), cy + (r + 55) * math.sin(a))], w=9, col=GOLD, key=f"{key}r{i}")
    wblob(d, cx, cy, r, r, fill=YEL, w=8, key=key, off=(0, 0))
    for i, sg in enumerate((-1, 1)):   # sunglasses
        wblob(d, cx + sg * 0.33 * r, cy - 0.12 * r, 0.27 * r, 0.18 * r, fill=INK, w=4, key=f"{key}g{i}", off=(0, 0))
    wline(d, [(cx - 0.1 * r, cy - 0.15 * r), (cx + 0.1 * r, cy - 0.15 * r)], w=5, key=key + "br")
    wline(d, [(cx - 0.3 * r, cy + 0.32 * r), (cx, cy + 0.42 * r), (cx + 0.32 * r, cy + 0.26 * r)], w=7, key=key + "sm")


def pajama_person(d, x, y, k, mood, arms, t, name):
    """A stick person in a striped pajama top and a nightcap."""
    wrect(d, x - 48 * k, y + 95 * k, x + 52 * k, y + 300 * k, fill=(170, 200, 255), w=6, key=name + "pj", off=(5, 4))
    for i in range(4):
        yy = y + (130 + i * 45) * k
        d.line([(x - 44 * k, yy), (x + 48 * k, yy)], fill=BLUE, width=max(3, int(8 * k)))
    p = StickPerson(x, y, k, name)
    p.draw(d, mood=mood, arms=arms, t=t)
    cap = [(x - 80 * k, y - 40 * k), (x + 78 * k, y - 52 * k), (x + 150 * k, y + 30 * k)]
    wpoly(d, cap, fill=RED, w=6, key=name + "cap")
    wblob(d, x + 150 * k, y + 34 * k, 18 * k, 18 * k, fill=WHITE, w=5, key=name + "pom", off=(0, 0))


def headphones(d, x, y, k, key="hp"):
    d.arc([x - 95 * k, y - 110 * k, x + 95 * k, y + 70 * k], 190, 350, fill=INK, width=max(4, int(12 * k)))
    for i, sg in enumerate((-1, 1)):
        wblob(d, x + sg * 88 * k, y - 4 * k, 22 * k, 34 * k, fill=RED, w=5, key=f"{key}{i}", off=(0, 0))


def note(d, x, y, s=1.0, key="nt"):
    wblob(d, x, y, 15 * s, 11 * s, fill=INK, w=3, key=key, off=(0, 0))
    wline(d, [(x + 13 * s, y), (x + 13 * s, y - 55 * s), (x + 34 * s, y - 42 * s)], w=5, key=key + "s")


BOOK_COLS = (RED, BLUE, GREEN, ORANGE, PURPLE, GOLD, BROWN)
SHELF_Y = (300, 470, 640, 810)


def shelf_books(x0, x1, seed):
    g = np.random.default_rng(seed)
    out = []
    for sy in SHELF_Y:
        x = x0 + 12
        while True:
            w = int(g.integers(24, 42)); h = int(g.integers(80, 125))
            if x + w > x1 - 12:
                break
            out.append((x, sy - h, x + w, sy, BOOK_COLS[int(g.integers(0, len(BOOK_COLS)))]))
            x += w + int(g.integers(0, 6))
    return out


BOOKS_L = shelf_books(60, 330, 11)
BOOKS_R = shelf_books(750, 1020, 12)


def bookshelf(d, x0, x1, books, gone=(), key="bs"):
    wrect(d, x0, 130, x1, 900, fill=(205, 150, 95), w=8, key=key, off=(6, 4))
    for i, (bx0, by0, bx1, by1, col) in enumerate(books):
        if i not in gone:
            d.rectangle([bx0, by0, bx1, by1], fill=col, outline=INK, width=3)
    for i, sy in enumerate(SHELF_Y):
        wline(d, [(x0, sy), (x1, sy)], w=8, key=f"{key}s{i}")


# ------------------------------------------------------------------ scenes
def hook(c):
    t = c.t
    tj = c.cue("jumped")
    s = c.state
    if "xs" not in s:
        g = np.random.default_rng(3)
        s["xs"] = np.linspace(80, 1000, 16)
        s["dl"] = g.uniform(0, 0.12, 16)
        s["col"] = g.integers(0, 4, 16)
    hs = []
    for i, x in enumerate(s["xs"]):
        tt = t - tj - s["dl"][i]
        hs.append(hop(tt % 1.0, 0, 0.78, 150) if tt > 0 else 0.0)
    if t > tj and t - tj < 0.5:
        for i, x in enumerate(s["xs"][::2]):
            c.d.line([(x, 1000 - 20), (x, 1000 - 20 - 120 * (1 - (t - tj) / 0.5))], fill=GREY, width=5)
    draw_people(c.img, [(x, 1000) for x in s["xs"]], [(0, -1)] * 16, hs, s["col"], size=58, sets=(STAND_B, JUMP_B))
    if t > tj:
        c.once("hook-jump", "whoosh")
    pop(c, "what if every human", 540, 100, fit("what if every human", 900, 100), at=0.0)
    pop(c, "on earth", 540, 215, 100, at=c.cue("on"))
    if t > tj:
        if c.once("hook-boom", "boom"):
            c.flash("hook-boom", (255, 230, 120))
        k = back((t - tj) / 0.3)
        if k > 0.03:
            wblob(c.d, 540, 488, 330 * k, 120 * k, fill=YEL, w=9, key="jb", off=(8, 6))
    pop(c, "JUMPED", 540, 480, 190, at=tj, col=RED, face=BRUSH, sfx=None)
    pop(c, "all at once?", 540, 700, 100, at=c.cue("all"))


def count(c):
    t = c.t
    tgo = c.cue("going")
    lift = ease((t - tgo) / 0.55)
    if t < tgo + 0.1:
        pop(c, "humans on earth:", 540, 60, 76, col=RED)
        counter(c, 540, 165, 8_200_000_000, at=c.cue("eight") - 0.1, dur=1.6, size=130)
        pop(c, "total weight:", 540, 285, 66, at=c.cue("Together"))
        counter(c, 540, 380, 400_000_000, at=c.cue("four"), dur=1.4, size=100, fmt="{:,} tonnes")
    ts = c.cue("seventy")
    if t > ts:
        c.once("pyr-pop", "scribble")
        dy = -300 * lift + (8 * math.sin(t * 40) if lift > 0 else 0)
        if lift > 0:   # rocket trails under every column of pyramids
            for i in range(10):
                x = 126 + i * 92 + 8 * math.sin(i * 3.1 + t * 20)
                c.d.line([(x, 840 + dy), (x, 840 + dy + 160 + 90 * lift)], fill=GREY, width=6)
        for i in range(70):
            if t > ts + i * 0.012:
                row, col = divmod(i, 10)
                pyramid(c.d, 126 + col * 92, 520 + row * 46 + dy, f"py{i}")
    if t < tgo:
        pop(c, "= about 70 great pyramids", 540, 900, 74, at=c.cue("Great"))
    else:
        c.once("pyr-lift", "whoosh")
        stamp(c, "GOING UP", 540, 840, 130, at=tgo + 0.05, ang=-6)
        z = math.exp(-(t - tgo) / 0.3)
        c.camera(zoom=1 + 0.12 * z, focus=(540, 560))


def alarm(c):
    t = c.t
    tset = c.cue("set") - 0.1
    if t < tset:
        tn = c.cue("night")
        sun(c.d, 960, 150, 62, t, key="asun")
        rot = t * 0.4
        earth(c.d, 540, 560, 330, rot, key="ae")
        night = ease((t - tn) / 0.4)
        if night > 0:
            ov = Image.new("RGBA", c.img.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).pieslice([540 - 334, 560 - 334, 540 + 334, 560 + 334], 90, 270, fill=(25, 30, 80, int(170 * night)))
            c.img.paste(ov, (0, 0), ov)
            wline(c.d, [(540, 226), (540, 894)], w=6, key="term")
            text(c.d, 380, 560, "night", 80, WHITE)
            text(c.d, 720, 560, "day", 80, INK)
        stamp(c, "PROBLEM #1", 540, 110, 100, at=0.1, ang=-5, sfx="pop")
        tb = c.cue("billions")
        if t > tb:   # alarms going off all over the night side
            c.once("alarms", "ticks", dur=1.2)
            g = np.random.default_rng(5)
            for i in range(26):
                a = g.uniform(math.pi * 0.6, math.pi * 1.4); rr = 310 * math.sqrt(g.uniform(0.05, 1))
                ax, ay = 540 + rr * math.cos(a), 560 + rr * math.sin(a)
                if t > tb + i * 0.04:
                    sparkle(c.d, ax, ay, 16 + 6 * math.sin(t * 30 + i), f"al{i}")
            z = ease((t - tb) / (tset - tb))
            c.camera(zoom=1 + 0.9 * z, focus=(540 - 170 * z, 560))
        return
    # the bedroom
    lt = t - tset
    wrect(c.d, 90, 110, 400, 380, fill=(30, 40, 90), w=8, key="win", off=(0, 0))
    wline(c.d, [(245, 110), (245, 380)], w=6, key="winm")
    wblob(c.d, 170, 190, 40, 40, fill=(250, 240, 190), w=5, key="moon", off=(0, 0))
    for i, (sx, sy) in enumerate(((320, 170), (300, 300), (150, 320), (360, 240))):
        sparkle(c.d, sx, sy, 10 + 3 * math.sin(t * 6 + i), f"st{i}")
    wline(c.d, [(40, 900), (1040, 900)], w=8, key="floor")
    wrect(c.d, 70, 720, 470, 830, fill=(150, 200, 255), w=8, key="bed")
    wrect(c.d, 60, 640, 90, 900, fill=BROWN, w=6, key="bedh")
    wrect(c.d, 85, 830, 460, 860, fill=BROWN, w=6, key="bedf")
    wblob(c.d, 160, 700, 70, 32, fill=WHITE, w=6, key="pillow")
    wrect(c.d, 780, 780, 980, 900, fill=(205, 150, 95), w=7, key="stand")
    alarm_clock(c.d, 880, 670, t, ringing=True)
    c.once("ring", "ding")
    for i in range(3):
        zy = 640 - ((lt * 60 + i * 50) % 150)
        text(c.d, 220 + i * 40, zy, "z", 50 + i * 8, GREY)
    tj = c.cue("jump") - tset
    h = hop(lt, tj, 0.9, 240)
    if lt > tj + 0.9:
        h = hop(lt, tj + 0.95, 0.8, 200)
    up = h > 2
    pajama_person(c.d, 620, 548 - h, 0.75, "happy" if up else "worried", "up" if up else "down", t, "sleeper")
    if up and h > 60:
        for i in range(4):
            x = 560 + i * 40
            c.d.line([(x, 960 - h * 0.6), (x, 1000 - h * 0.3)], fill=GREY, width=5)
    if lt > tj:
        c.once("pj-jump", "boing")
    stamp(c, "PAJAMA MODE", 735, 230, 78, at=c.cue("pajamas"), ang=-6)


def push(c):
    t = c.t
    tk = c.cue("kicks")
    ground_arc(c.d)
    hs = []
    for i in range(21):
        if t < tk:
            hs.append(0.0)
        else:
            u = (t - tk - (i % 3) * 0.03) / 0.55
            hs.append(120 * ease(u) + (5 * math.sin(t * 4 + i) if u > 1 else 0))
    if tk < t < tk + 0.6:
        for (bx, by), (nx, ny), h in zip(ARC_B, ARC_N, hs):
            c.d.line([(bx + nx * 6, by + ny * 6), (bx + nx * (h * 0.8), by + ny * (h * 0.8))], fill=GREY, width=5)
    draw_people(c.img, ARC_B, ARC_N, hs, ARC_COL, size=58, sets=(STAND_B, JUMP_B))
    if t > tk:
        if c.once("kick", "boing"):
            c.flash("kick")
        if t - tk < 0.6:
            dust(c.d, 540, 860, ease((t - tk) / 0.6), key="kd")
        p = math.exp(-(t - tk) / 0.25)
        c.camera(zoom=1 + 0.14 * p, focus=(540, 760))
    te = c.cue("Earth") - 0.1
    if t < te:
        pop(c, "everyone: GO!", 540, 200, 130, at=tk, col=RED, face=BRUSH)
    else:
        c.once("mag", "whoosh")
        k = back((t - te) / 0.35)
        R = 190 * k
        if R > 6:
            wline(c.d, [(540 + 0.7 * R, 290 + 0.7 * R), (540 + 1.15 * R, 290 + 1.1 * R)], w=22, col=BROWN, key="mh")
            wblob(c.d, 540, 290, R, R, fill=WHITE, w=12, key="mag", off=(0, 0))
            if k > 0.9:
                atom(c.d, 540, 290, 140, t)
        tw = c.cue("width")
        if t > tw:
            g = ease((t - tw) / 0.3)
            arrow(c.d, 540, 455, 540 - 160 * g, 455, w=7, col=RED, key="wa1", head=24)
            arrow(c.d, 540, 455, 540 + 160 * g, 455, w=7, col=RED, key="wa2", head=24)
        pop(c, "< 1/1000 of one atom", 540, 545, 76, at=c.cue("less"), col=RED, face=BRUSH)


def land(c):
    t = c.t
    tl, tt = c.cue("land"), c.cue("Thud")
    ts = c.cue("sun") - 0.25
    if t < ts:
        ground_arc(c.d)
        hs = []
        for i in range(21):
            if t < tl - 0.25:
                hs.append(120 + 5 * math.sin(t * 4 + i))
            else:
                u = clamp((t - (tl - 0.25)) / (tt - tl + 0.25))
                hs.append(120 * (1 - u * u))
        if tl - 0.25 < t < tt:
            for (bx, by), (nx, ny), h in zip(ARC_B, ARC_N, hs):
                ox, oy = bx + nx * (h + 50), by + ny * (h + 50)
                c.d.line([(ox, oy), (ox + nx * 70, oy + ny * 70)], fill=GREY, width=5)
        draw_people(c.img, ARC_B, ARC_N, hs, ARC_COL, size=58, sets=(STAND_B, JUMP_B))
        if t > tt:
            if c.once("landing", "crash"):
                c.flash("landing")
            g = ease((t - tt) / 0.7)
            if t - tt < 0.9:
                dust(c.d, 300, 870, g, key="ld1")
                dust(c.d, 780, 870, g, key="ld2")
            p = math.exp(-(t - tt) / 0.3)
            c.camera(zoom=1 + 0.25 * p, focus=(540, 820))
            stamp(c, "THUD.", 540, 560, 140, at=tt + 0.02, ang=-8, sfx=None)
        counter(c, 540, 160, 1_000_000_000_000, at=c.cue("trillion") - 0.1, dur=1.2, size=120)
        pop(c, "joules", 540, 285, 84, at=c.cue("joules"), sfx=None)
        return
    lt = t - ts
    sun(c.d, 190, 190, 95, t, key="lsun")
    g = bars(c, [("all of us", 1, ORANGE), ("the sun", 17, YEL)], base=850, top=420, at=ts + 0.15)
    if g and g > 0.9:
        for i in range(5):   # sunbeams onto the sun's bar
            u = ((t * 1.6 + i * 0.2) % 1.0)
            x0, y0, x1, y1 = 260 + i * 12, 260 + i * 6, 640 + i * 45, 420
            c.d.line([(lerp(x0, x1, u), lerp(y0, y1, u)), (lerp(x0, x1, min(1, u + 0.15)), lerp(y0, y1, min(1, u + 0.15)))],
                     fill=GOLD, width=10)
        text(c.d, 350, 760, "1 trillion J", 60)
        text(c.d, 730, 370, "17 trillion J", 64, RED)
    pop(c, "every 0.0001 s", 690, 135, 80, at=c.cue("every"), col=RED, face=BRUSH)
    for i, (sx, sy) in enumerate(((960, 260), (470, 560), (990, 690))):
        if lt > 1.0:
            sparkle(c.d, sx, sy, 16 + 10 * (0.5 + 0.5 * math.sin(t * 7 + i * 2)), f"lsp{i}")


TW_N = 30


def twist(c):
    t = c.t
    s = c.state
    cx, cy, R = 540, 630, 220
    if "ang" not in s:
        g = np.random.default_rng(8)
        s["ang"] = np.linspace(0, 2 * np.pi, TW_N, endpoint=False) + g.uniform(-0.06, 0.06, TW_N)
        s["col"] = g.integers(0, 4, TW_N)
    tl = c.cue("live")
    t1 = c.cue("one", 0)
    t2 = c.cue("far")
    tc = c.cue("cancels")
    spin = t * 0.15
    if t < tc:
        stamp(c, "THE TWIST", 540, 140, 96, at=max(0.1, c.cue("twist") - 0.2), ang=-5)
    earth(c.d, cx, cy, R, t * 0.5, key="te")
    bases, norms, hs, cols = [], [], [], []
    for i, a0 in enumerate(s["ang"]):
        if t < tl + i * 0.02:
            continue
        a = a0 + spin
        nx, ny = math.cos(a), math.sin(a)
        if t > tc:
            h = hop((t - tc) % 0.7, 0, 0.6, 70)
        elif nx < -0.3 and t > t1:
            h = hop((t - t1) % 0.7, 0, 0.6, 80)
        elif nx > 0.3 and t > t2:
            h = hop((t - t2) % 0.7, 0, 0.6, 80)
        else:
            h = 0.0
        bases.append((cx + R * nx, cy + R * ny)); norms.append((nx, ny)); hs.append(h); cols.append(s["col"][i])
    if t > tl:
        c.once("ppl", "scribble")
    draw_people(c.img, bases, norms, hs, cols, size=58, sets=(STAND_B, JUMP_B))
    shrink = 1 - ease((t - tc) / 0.3)
    if t > t1 and shrink > 0.02:
        c.once("arr1", "whoosh")
        g = ease((t - t1) / 0.3) * shrink
        arrow(c.d, 430, 590, 430 + 230 * g, 560, w=16, col=RED, key="ta1", head=46)
    if t > t2 and shrink > 0.02:
        c.once("arr2", "whoosh")
        g = ease((t - t2) / 0.3) * shrink
        arrow(c.d, 650, 680, 650 - 230 * g, 650, w=16, col=RED, key="ta2", head=46)
    if t > tc:
        if t - tc < 0.7:
            dust(c.d, 540, 640, ease((t - tc) / 0.7) * 0.5, key="tdust")
        stamp(c, "NET PUSH: ~0", 540, 140, 96, at=tc + 0.15, ang=-5)
        p = math.exp(-(t - tc - 0.15) / 0.3) if t > tc + 0.15 else 0
        c.camera(zoom=1 + 0.1 * p)
    else:
        c.camera(zoom=1 + 0.04 * ease(t / tc), focus=(540, 540))


def kevin(c):
    t = c.t
    tk = c.cue("Kevin") - 0.1
    if t < tk:   # earth: unbothered
        earth(c.d, 540, 560, 300, t * 0.4, key="ke")
        earth_face(c.d, 540, 560, 300, "bored")
        if t > c.cue("barely"):
            c.once("meh", "pop")
            bubble(c.d, 800, 190, "meh.", 80, key="meh")
        return
    lt = t - tk
    tj = c.cue("jumped")
    ta = c.cue("Alone")
    tlib = c.cue("library")
    landed = t > ta
    # library
    gone = (2, 5, 9) if landed else ()
    bookshelf(c.d, 60, 330, BOOKS_L, gone, key="bl")
    bookshelf(c.d, 750, 1020, BOOKS_R, gone, key="br")
    wline(c.d, [(40, 900), (1040, 900)], w=8, key="lfloor")
    if landed:   # books rain off the shelves
        dt = t - ta
        for n, (books, gx) in enumerate(((BOOKS_L, 0), (BOOKS_R, 0))):
            for i in gone:
                bx0, by0, bx1, by1, col = books[i]
                y = by0 + 0.5 * 3200 * max(0, dt - 0.05 * i) ** 2
                if y + (by1 - by0) < 895:
                    c.d.rectangle([bx0, y, bx1, y + (by1 - by0)], fill=col, outline=INK, width=3)
                else:
                    w = by1 - by0
                    xx = bx0 + (20 if n == 0 else -60)
                    c.d.rectangle([xx, 868, xx + w, 897], fill=col, outline=INK, width=3)
    for name, rx, flip in (("lib1", 190, 1), ("lib2", 890, -1)):
        rp = StickPerson(rx, 688, 0.45, name)
        rp.draw(c.d, mood="worried" if landed else "calm", t=t)
        wrect(c.d, rx - 40, 760, rx + 40, 820, fill=GREEN if flip > 0 else PURPLE, w=5, key=name + "book", off=(3, 2))
    # kevin's late jump: one big floaty hop that lands on "Alone"
    h = hop(t, tj, ta - tj, 300)
    up = h > 2
    ky = 571 - h
    if up:
        for i in range(5):
            x = 470 + i * 35
            c.d.line([(x, 930 - h * 0.4), (x, 990 - h * 0.15)], fill=GREY, width=5)
    kv = StickPerson(540, ky, 0.7, "kevin")
    kv.draw(c.d, mood="happy" if up else ("panic" if landed else "calm"), arms="up" if up else "down", t=t)
    headphones(c.d, 540, ky, 0.7)
    if not up and not landed:
        for i in range(3):
            u = ((lt * 0.8 + i * 0.33) % 1.0)
            note(c.d, 640 + 50 * u + 20 * i, 520 - 160 * u, 0.9, key=f"nt{i}")
        text(c.d, 540, 330, "kevin", 70, RED)
        arrow(c.d, 540, 370, 540, 470, w=7, col=RED, key="ktag", head=28)
    if t > tj:
        c.once("kjump", "boing")
        if not landed:
            pop(c, "1 second late", 540, 140, 90, at=c.cue("late"), col=RED, face=BRUSH, sfx=None)
    if landed:
        if c.once("klanding", "crash"):
            c.flash("klanding")
        if t - ta < 0.8:
            dust(c.d, 540, 890, ease((t - ta) / 0.8), key="kd")
        wblob(c.d, 540, 200, 200, 95, fill=WHITE, w=0, key="alb", off=(0, 0))
        stamp(c, "ALONE.", 540, 200, 120, at=ta + 0.02, ang=-6, sfx=None)
        p = math.exp(-(t - ta) / 0.3)
        z = ease((t - ta) / 1.4)
        c.camera(zoom=1 + 0.18 * p + 0.06 * z, focus=(540, 540))
    if t > tlib:
        wblob(c.d, 540, 375, 270, 72, fill=WHITE, w=0, key="ilb", off=(0, 0))
        stamp(c, "IN A LIBRARY", 540, 375, 76, at=tlib + 0.1, ang=4)
        bubble(c.d, 250, 540, "SHHH!", 64, key="shh")


def cta(c):
    t = c.t
    s = c.state
    if "xs" not in s:
        g = np.random.default_rng(12)
        s["xs"] = np.linspace(80, 1000, 15)
        s["ph"] = g.uniform(0, 1, 15)
        s["col"] = g.integers(0, 4, 15)
    hs = [hop((t + s["ph"][i]) % 1.0, 0, 0.75, 110) for i in range(15)]
    draw_people(c.img, [(x, 1000) for x in s["xs"]], [(0, -1)] * 15, hs, s["col"])
    wrect(c.d, 110, 110, 970, 800, fill=WHITE, w=10, key="ctabox", off=(0, 0))
    pop(c, "what should", 540, 210, 100)
    pop(c, "8 billion of us", 540, 345, 130, at=c.cue("eight"), col=RED, face=BRUSH)
    pop(c, "try next?", 540, 480, 110, at=c.cue("try"))
    pop(c, "comment below", 540, 620, 84, at=c.cue("Tell"), sfx=None)
    y = 680 + 12 * math.sin(t * 8)
    arrow(c.d, 540, y, 540, y + 80, w=10, col=INK, key="cta")


def thumbnail(c):
    """The whole planet mid-jump: a worried Earth with people launching off it in every direction. No text."""
    s = c.state
    cx, cy, R = 540, 530, 250
    if "ang" not in s:
        g = np.random.default_rng(21)
        n = 20
        s["ang"] = np.linspace(0, 2 * np.pi, n, endpoint=False) + g.uniform(-0.05, 0.05, n)
        s["h"] = g.uniform(30, 110, n)
        s["big"] = [make_sprite(lambda d, x, y, L, v, c=c: person(d, x, y, L, v, c, "jump"), 92) for c in COLS]
        s["col"] = g.integers(0, 4, n)
    speedlines(c.d, cx, cy, 470, 1150, 48, "thsp", w=7)
    earth(c.d, cx, cy, R, 0.3, key="the")
    earth_face(c.d, cx, cy, R, "panic", key="thf")
    bases, norms, hs = [], [], []
    for a, h in zip(s["ang"], s["h"]):
        nx, ny = math.cos(a), math.sin(a)
        bases.append((cx + R * nx, cy + R * ny)); norms.append((nx, ny)); hs.append(h)
        c.d.line([(cx + (R + 10) * nx, cy + (R + 10) * ny), (cx + (R + h - 4) * nx, cy + (R + h - 4) * ny)], fill=GREY, width=5)
    draw_people(c.img, bases, norms, hs, s["col"], size=92, sets=(s["big"], s["big"]))


SCENES = {"hook": hook, "count": count, "alarm": alarm, "push": push, "land": land,
          "twist": twist, "kevin": kevin, "cta": cta}
