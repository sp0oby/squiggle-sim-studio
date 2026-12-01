"""ep004: What if every US kid's SpaceX share were worth $1 million?
Real-news episode: the billionaire is a plain labeled stick doodle (no likeness, no logos)."""
from engine.kit import *

CREAM = (255, 245, 210)
MONEY = (170, 215, 160)
MARS = (215, 95, 55)


# ------------------------------------------------------------------ props
def kid(d, cx, cy, L, var):
    cols = [RED, BLUE, GREEN, ORANGE, PURPLE, PINK]
    wblob(d, cx, cy - L * 0.3, L * 0.18, L * 0.18, fill=SKIN, w=3, key=f"kh{var}")
    wrect(d, cx - L * 0.15, cy - L * 0.1, cx + L * 0.15, cy + L * 0.25, fill=cols[var % 6], w=3, key=f"kb{var}")
    wline(d, [(cx - L * 0.1, cy + L * 0.25), (cx - L * 0.12, cy + L * 0.45)], w=3, key=f"kl{var}")
    wline(d, [(cx + L * 0.1, cy + L * 0.25), (cx + L * 0.12, cy + L * 0.45)], w=3, key=f"kr{var}")


def cert_sprite(d, cx, cy, L, var):
    wrect(d, cx - L * 0.45, cy - L * 0.3, cx + L * 0.45, cy + L * 0.3, fill=CREAM, w=3, key=f"cs{var}", off=(2, 2))
    wrect(d, cx - L * 0.33, cy - L * 0.18, cx + L * 0.33, cy + L * 0.18, w=2, col=GOLD, key=f"csi{var}", off=(0, 0))


def bill_sprite(d, cx, cy, L, var):
    wrect(d, cx - L * 0.45, cy - L * 0.22, cx + L * 0.45, cy + L * 0.22, fill=MONEY, w=3, key=f"bs{var}", off=(2, 2))
    wblob(d, cx, cy, L * 0.1, L * 0.1, fill=(40, 110, 50), w=2, key=f"bsd{var}", off=(0, 0))


KID = make_sprite(kid, 70)
CERT = make_sprite(cert_sprite, 34)
BILL = make_sprite(bill_sprite, 56)


def rocket(d, x, y, s=1.0, k="r", fire=0.0, label=None):
    if fire:
        wpoly(d, [(x - 30 * s, y + 120 * s), (x, y + (190 + 50 * fire) * s), (x + 30 * s, y + 120 * s)], fill=ORANGE, key=k + "f")
        wpoly(d, [(x - 16 * s, y + 120 * s), (x, y + (150 + 30 * fire) * s), (x + 16 * s, y + 120 * s)], fill=YEL, w=4, key=k + "f2")
    wpoly(d, [(x - 45 * s, y + 70 * s), (x - 85 * s, y + 130 * s), (x - 40 * s, y + 120 * s)], fill=RED, key=k + "w1")
    wpoly(d, [(x + 45 * s, y + 70 * s), (x + 85 * s, y + 130 * s), (x + 40 * s, y + 120 * s)], fill=RED, key=k + "w2")
    wpoly(d, [(x, y - 150 * s), (x - 45 * s, y - 60 * s), (x - 45 * s, y + 125 * s), (x + 45 * s, y + 125 * s), (x + 45 * s, y - 60 * s)], fill=WHITE, key=k + "b")
    wblob(d, x, y - 20 * s, 22 * s, 22 * s, fill=SKY, w=6, key=k + "win")
    if label:
        text(d, x, y + 70 * s, label, int(40 * s), RED, face=BRUSH)


def certificate(d, x, y, k, label="1 SHARE", s=1.0):
    wrect(d, x - 190 * s, y - 120 * s, x + 190 * s, y + 120 * s, fill=CREAM, w=8, key=k)
    wrect(d, x - 160 * s, y - 92 * s, x + 160 * s, y + 92 * s, w=4, col=GOLD, key=k + "i", off=(0, 0))
    text(d, x, y - 20 * s, label, int(80 * s), INK, face=BRUSH)
    text(d, x, y + 50 * s, "space company", int(44 * s), GREY)


def mini_cert(d, x, y, k):
    wrect(d, x - 30, y - 20, x + 30, y + 20, fill=CREAM, w=4, key=k, off=(3, 2))
    wrect(d, x - 20, y - 11, x + 20, y + 11, w=2, col=GOLD, key=k + "i", off=(0, 0))


def earth(d, x, y, r, k="earth"):
    wblob(d, x, y, r, r, fill=SKY, w=8, key=k, off=(0, 0))
    wblob(d, x - r * 0.3, y - r * 0.25, r * 0.35, r * 0.28, fill=GREEN, w=5, key=k + "a", off=(0, 0))
    wblob(d, x + r * 0.35, y + r * 0.3, r * 0.3, r * 0.22, fill=GREEN, w=5, key=k + "b", off=(0, 0))


def mars(d, x, y, r, k="mars", city=0.0):
    wblob(d, x, y, r, r, fill=MARS, w=8, key=k, off=(0, 0))
    wblob(d, x - r * 0.35, y + r * 0.3, r * 0.16, r * 0.12, fill=(180, 70, 40), w=4, key=k + "c1", off=(0, 0))
    wblob(d, x + r * 0.4, y - r * 0.35, r * 0.12, r * 0.09, fill=(180, 70, 40), w=4, key=k + "c2", off=(0, 0))
    if city > 0:   # little domes rising out of the top
        for i, dx in enumerate((-0.45, -0.15, 0.15, 0.45)):
            h = r * 0.22 * clamp(city * 4 - i)
            if h > 2:
                cx, cy = x + dx * r, y - r * math.sqrt(1 - dx * dx) + 8
                c_ = (230, 240, 255)
                d.pieslice([cx - r * 0.13, cy - h, cx + r * 0.13, cy + h], 180, 360, fill=c_, outline=INK, width=5)


def pony(d, x, y, s=1.0, t=0.0):
    hop = abs(math.sin(t * 8)) * 10 * s
    y = y - hop
    for i, dx in enumerate((-60, -30, 40, 70)):
        wline(d, [(x + dx * s, y + 30 * s), (x + (dx + 4 * math.sin(t * 16 + i)) * s, y + 110 * s)], w=9, key=f"pl{i}")
    wblob(d, x, y, 100 * s, 55 * s, fill=PINK, w=8, key="pbody")
    wline(d, [(x + 60 * s, y - 20 * s), (x + 95 * s, y - 95 * s)], w=30 * s, col=INK, key="pnecko")
    wline(d, [(x + 60 * s, y - 20 * s), (x + 95 * s, y - 95 * s)], w=20 * s, col=PINK, key="pneck")
    wblob(d, x + 120 * s, y - 115 * s, 50 * s, 32 * s, fill=PINK, w=7, key="phead")
    wblob(d, x + 135 * s, y - 122 * s, 6 * s, 6 * s, fill=INK, w=3, key="peye")
    for i in range(4):
        wline(d, [(x + (70 - i * 8) * s, y - (130 - i * 25) * s), (x + (45 - i * 8) * s, y - (110 - i * 25) * s)], w=10, col=PURPLE, key=f"pm{i}")
    wline(d, [(x - 95 * s, y - 10 * s), (x - 140 * s, y + 30 * s + 8 * math.sin(t * 10)), (x - 130 * s, y + 60 * s)], w=12, col=PURPLE, key="ptail")


def wifi(d, x, y, s=1.0, k="wifi"):
    for i, r in enumerate((40, 80, 120)):
        d.arc([x - r * s, y - r * s, x + r * s, y + r * s], 225, 315, fill=INK, width=int(14 * s))
    wblob(d, x, y - 6 * s, 13 * s, 13 * s, fill=INK, w=4, key=k + "dot", off=(0, 0))


class Crowd:
    """Upright kids milling side to side in a box (kids are drawn upright, so no rotation)."""
    def __init__(self, n, box, seed=0):
        g = np.random.default_rng(seed)
        x0, y0, x1, y1 = box
        self.box, self.g = box, g
        self.x = g.uniform(x0, x1, n); self.y = np.sort(g.uniform(y0, y1, n)); self.v = g.uniform(-2.5, 2.5, n)
        self.ph = g.uniform(0, 6, n)

    def draw(self, img, t):
        x0, _, x1, _ = self.box
        self.v += self.g.normal(0, 0.25, len(self.v)); self.v = np.clip(self.v, -3, 3)
        self.x += self.v
        bounce = (self.x < x0) | (self.x > x1)
        self.v[bounce] *= -1; self.x = np.clip(self.x, x0, x1)
        for x, y, p in zip(self.x, self.y, self.ph):
            put(img, KID, x, y - abs(math.sin(t * 7 + p)) * 8, 1, 0)


# ------------------------------------------------------------------ scenes
def hook(c):
    s = c.state
    for i in range(10):
        sparkle(c.d, (i * 197) % 980 + 50, (i * 263 + c.t * 50) % 980 + 30, 9, f"hs{i}")
    rocket(c.d, 930, 900 - 560 * ease_in_out(c.t / c.T), 0.6, "hr", fire=abs(math.sin(c.t * 20)))
    pop(c, "what if every kid's", 520, 90, 90, at=0.0)
    pop(c, "space share", 520, 200, 120, at=c.cue("SpaceX"), col=BLUE, face=BRUSH)
    ts = c.cue("share")
    if c.t > ts:
        p = back(c.at(ts, 0.35))
        certificate(c.d, 520, 410, "hc", s=0.85 * p)
    tm = c.cue("million")
    if c.t > tm:
        starburst(c.d, 520, 760, 250, back(c.at(tm, 0.3)), key="hb")
        c.camera(zoom=1.0 + 0.06 * ease(c.at(tm, 0.3)), focus=(520, 540))
    pop(c, "$1,000,000?", 520, 760, 130, at=tm, col=RED, face=BRUSH, sfx="boom")
    if c.t > tm:
        c.flash("hookflash", (255, 230, 120))
    m = s.setdefault("kids", March(9, KID, -60, 975, gap=95, speed=5, direction=1))
    m.draw(c.img, c.t)


def news(c):
    s = c.state
    stamp(c, "THIS PART IS REAL", 540, 85, 80, at=0.05, ang=-4, sfx="pop")
    b = StickPerson(220, 330, scale=0.65, name="billionaire")
    tp = c.cue("pledged")
    b.draw(c.d, mood="happy", arms="point" if c.t > tp else "down", t=c.t)
    wrect(c.d, 70, 690, 370, 760, fill=WHITE, w=5, key="lbl", off=(0, 0))
    text(c.d, 220, 724, "a billionaire", 50, RED)
    crowd = s.setdefault("crowd", Crowd(12, (590, 330, 1010, 620), seed=3))
    crowd.draw(c.img, c.t)
    pop(c, "every US kid", 800, 700, 66, at=c.cue("every"), col=BLUE)
    hand = (220 + 190 * 0.65, 330 + 120 * 0.65)
    if c.t > tp:
        for i in range(12):
            t0 = tp + i * 0.13
            if c.t < t0:
                continue
            p = ease_in_out(c.at(t0, 0.55))
            tx, ty = crowd.x[i], crowd.y[i] - 50
            x = lerp(hand[0], tx, p); y = lerp(hand[1], ty, p) - 160 * math.sin(math.pi * p)
            mini_cert(c.d, x, y, f"nc{i}")
            if p >= 1:
                c.once(f"land{i}", "pop" if i % 3 == 0 else None)
    th = c.cue("hundred")
    if c.t > th:
        p = back(c.at(th, 0.3))
        wrect(c.d, 540 - 400 * p, 790, 540 + 400 * p, 920, fill=MONEY, w=8, key="tag")
        c.camera(zoom=1.0 + 0.05 * ease(c.at(th, 0.3)), focus=(540, 520))
    pop(c, "1 share = about $140", 540, 855, 84, at=th, col=(30, 100, 40), face=BRUSH, sfx="ding")
    pop(c, "(pledged on X, oct 2026 · source: newsweek)", 540, 985, 40, at=th + 0.5, col=GREY, sfx=None)


def big(c):
    pop(c, "one share:", 540, 70, 80, col=RED)
    tm = c.cue("million")
    base, top = 860, 300
    g = bars(c, [("today", 140, GREEN), ("what if", 1_000_000, GOLD)], base=base, top=top, at=tm, dur=1.2)
    g = g or 0
    if g > 0.2:
        text(c.d, 350, base - 150, "$140", 80, (30, 100, 40), face=BRUSH)
        arrow(c.d, 350, base - 100, 350, base - 20, col=(30, 100, 40), key="tiny")
    ytop = base - (base - top) * g
    if g > 0.9:
        text(c.d, 730, top + 90, "$1M", 90, RED, face=BRUSH)
    tt = c.cue("times")
    ry = ytop - 135
    if c.t > tt:
        k = c.at(tt, 0.9)
        ry -= 1100 * k * k
        c.once("liftoff", "whoosh")
        for j in range(5):   # smoke trail
            wline(c.d, [(700 + j * 15, ry + 200), (700 + j * 15, min(ytop, ry + 600))], w=5, col=GREY, key=f"trail{j}")
    if g > 0.05:
        rocket(c.d, 730, ry, 0.55, "br", fire=abs(math.sin(c.t * 22)) if c.t > tt else 0)
    stamp(c, "7,000x MORE", 340, 470, 90, at=c.cue("seven"), ang=-8)
    if c.t > tm:
        c.camera(zoom=1.0 + 0.06 * ease(c.at(tm, c.T)), focus=(540, 520))


def musk(c):
    pop(c, "his shares:", 540, 60, 70, col=RED)
    t6 = c.cue("six")
    counter(c, 540, 160, 6_400_000_000, at=t6 - 0.2, dur=1.8, size=110)
    pop(c, "x $1,000,000 each", 540, 265, 70, at=c.cue("That"))
    tq = c.cue("quadrillion")
    stamp(c, "$6.4 QUADRILLION", 540, 390, 100, at=tq, ang=-4)
    tm = c.cue("More")
    # the seesaw: Earth alone first (tilted down on its side), then his shares slam down
    land = tm + 0.35
    if c.t < land:
        ang = -0.14
    else:
        e = c.t - land
        ang = 0.30 - 0.44 * math.exp(-e * 7) * math.cos(e * 16)
        ang = min(ang, 0.30)
    px, py, L = 540, 820, 380
    cs, sn = math.cos(ang), math.sin(ang)
    lx, ly = px - L * cs, py + L * sn
    rx, ry = px + L * cs, py - L * sn
    wpoly(c.d, [(px, py), (px - 70, 950), (px + 70, 950)], fill=TAN, key="piv")
    wline(c.d, [(60, 950), (1020, 952)], w=6, key="gr")
    wline(c.d, [(lx, ly), (rx, ry)], w=16, key="beam")
    earth(c.d, rx - 20 * cs, ry - 92, 90, "e1")
    text(c.d, 790, 995, "all the wealth on earth", 44, BLUE)
    if c.t > tm:   # the pile of shares drops in from the sky
        k = clamp((c.t - tm) / 0.35)
        drop = (1 - k * k) * -700
        for i in range(12):
            row, col = divmod(i, 4)
            ox = (col - 1.5) * 62 + (row % 2) * 20 - 30
            x = lx + 60 + ox * cs
            y = ly - 26 - row * 40 + drop + (ox + 30) * sn * -1
            mini_cert(c.d, x, y, f"pile{i}")
        text(c.d, 290, 995, "his shares", 44, RED)
        if c.t > land:
            c.once("slam", "thud")
            c.flash("slam", (255, 240, 200))
            if c.t - land < 0.7:
                dust(c.d, lx + 60, 950, ease((c.t - land) / 0.7), "sd")
            p = math.exp(-(c.t - land) / 0.4)
            c.camera(zoom=1 + 0.06 * p, focus=(540, 500))
    pop(c, "MORE THAN EARTH", 320, 600, 72, at=land + 0.3, col=RED, face=BRUSH, sfx="boing")


def kevin(c):
    s = c.state
    k = StickPerson(280, 330, scale=0.85, name="kevin")
    tn, tmil, ta = c.cue("nothing"), c.cue("millionaire"), c.cue("asks")
    begging = c.t > ta
    k.draw(c.d, mood="panic" if begging else ("worried" if c.t > tn else "calm"), arms="up" if begging else "down", t=c.t)
    if not begging:
        text(c.d, 280, 165, "kevin", 70, RED)
        pop(c, "age 34", 280, 228, 60, at=c.cue("thirty"))
    stamp(c, "$0", 300, 560, 120, at=tn, ang=-8, sfx="bonk")
    son = StickPerson(790, 560, scale=0.5, name="son")
    rich = c.t > tmil
    if rich:
        rays(c.d, 790, 640, c.t, n=10, r0=170, r1=330, key="sr")
    son.draw(c.d, mood="smug" if rich else "calm", arms="up" if rich and not begging else "down", t=c.t)
    text(c.d, 790, 930, "his son, 8", 56, RED)
    if rich:
        crown(c.d, 790, 500, 0.5, "sc")
        rain = s.setdefault("rain", [])
        g = np.random.default_rng(int(c.t * 30))
        if len(rain) < 40 and int(c.t * 30) % 2 == 0:
            rain.append([g.uniform(560, 1020), -40.0, g.uniform(-1.5, 1.5), g.uniform(5, 9)])
        for r_ in rain:
            r_[1] += r_[3]; r_[0] += r_[2] + 2 * math.sin(r_[1] / 40)
            if r_[1] > 900:
                r_[1] = -40
            put(c.img, BILL, r_[0], r_[1], math.cos(r_[1] / 50), math.sin(r_[1] / 50) * 0.6)
    pop(c, "MILLIONAIRE", 790, 330, 80, at=tmil, col=(30, 120, 40), face=BRUSH, sfx="ding")
    if begging:
        bubble(c.d, 330, 100, "allowance? please?", 58, key="kb")
        c.camera(zoom=1.0 + 0.1 * ease(c.at(ta, 0.4)), focus=(540, 520))


def space(c):
    s = c.state
    te, tr, tc, tk = c.cue("explodes"), c.cue("rocket"), c.cue("city"), c.cue("Kids")
    for i in range(14):
        sparkle(c.d, (i * 211) % 1000 + 40, (i * 137) % 560 + 30, 8 + 5 * (0.5 + 0.5 * math.sin(c.t * 5 + i)), f"ss{i}")
    wline(c.d, [(0, 980), (1080, 984)], w=7, key="sgr")
    if c.t < tr:
        boom(c, 540, 480, 300, at=te)
        if c.t > te:
            speedlines(c.d, 540, 480, 330, 900, 40, "sxsp")
            wrect(c.d, 170, 420, 910, 540, fill=WHITE, w=7, key="sbx", off=(0, 0))
            c.camera(zoom=1 + 0.12 * math.exp(-(c.t - te) / 0.3), focus=(540, 480))
        pop(c, "SPACE BOOM!", 540, 480, 110, at=te, col=RED, face=BRUSH, sfx=None)
        return
    # Mars hangs in the corner once the city line arrives
    if c.t > tc:
        mr = 170 * back(c.at(tc, 0.35))
        mars(c.d, 820, 280, mr, "m1", city=c.at(tc + 0.2, 1.0))
        if c.t < tk:
            pop(c, "a city on mars", 380, 220, 84, at=tc + 0.1, col=MARS, face=BRUSH)
    else:
        pop(c, "1 launch every hour", 540, 120, 86, at=tr)
    # rockets launch on a schedule from three pads
    for i in range(7):
        t0 = tr + i * 0.75
        if c.t < t0:
            continue
        x = (230, 540, 850)[i % 3]
        k = c.t - t0
        y = 840 - 260 * k * k
        if y < -300:
            continue
        c.once(f"launch{i}", "whoosh" if i < 3 else None)
        rocket(c.d, x, y, 0.5, f"sr{i}", fire=abs(math.sin(c.t * 20 + i)))
        if k < 0.5:
            dust(c.d, x, 950, ease(k / 0.5), f"sd{i}")
    if c.t > tk:   # kids line up to vote
        m = s.setdefault("voters", March(10, KID, -60, 945, gap=80, speed=6, direction=1))
        m.draw(c.img, c.t)
        wrect(c.d, 860, 820, 1010, 975, fill=WHITE, w=8, key="ballot")
        wline(c.d, [(890, 835), (980, 835)], w=8, key="slot")
        text(c.d, 935, 905, "VOTE", 46, RED, face=BRUSH)
        wrect(c.d, 90, 470, 640, 640, fill=WHITE, w=7, key="vbox", off=(0, 0))
        pop(c, "kids vote:", 365, 515, 66, at=tk)
        pop(c, "which planet next?", 365, 590, 66, at=tk + 0.3, col=BLUE, sfx=None)


def twist(c):
    s = c.state
    stamp(c, "THE TWIST", 540, 80, 100, at=c.cue("twist"), ang=-5)
    t7, tp, tpr, tcr = c.cue("Seventy"), c.cue("pony"), c.cue("price"), c.cue("crashes")
    if c.t < tpr:
        # every kid's share pours into one giant SELL button (real swarm)
        wblob(c.d, 540, 500, 210, 150, fill=RED, w=10, key="sell", off=(0, 0))
        g = np.random.default_rng(7)
        a = g.uniform(0, 2 * np.pi, 900); r = np.sqrt(g.uniform(0, 1, 900))
        tg = np.column_stack([540 + 180 * r * np.cos(a), 500 + 125 * r * np.sin(a)])
        sw = s.setdefault("sw", Swarm(CERT, tg, start=t7, end=t7 + 2.6, speed=(9, 16), seed=4))
        sw.draw(c.img, c.t)
        wrect(c.d, 400, 445, 680, 555, fill=RED, w=7, key="selltag", off=(0, 0))
        text(c.d, 540, 500, "SELL", 110, WHITE, face=BRUSH)
        if c.t > t7:
            wrect(c.d, 150, 700, 930, 800, fill=WHITE, w=6, key="cnt", off=(0, 0))
            n = int(72_000_000 * min(1, sw.arrived_count() / 860))
            text(c.d, 540, 750, f"kids selling: {n:,}", 64)
        if c.t > tp:
            pony(c.d, 800, 880, 0.95, c.t)
            pop(c, "to buy a pony", 310, 900, 72, at=tp, col=PURPLE, face=BRUSH)
        return
    # the price, a rocket, nose-dives back to Earth
    land = tcr + 0.45
    k = clamp((c.t - tpr) / (land - tpr))
    y = lerp(220, 760, k * k)
    if c.t < land:
        c.once("fall", "whistle")
        for j in range(6):   # streaks behind the falling price
            xx = 470 + j * 28
            wline(c.d, [(xx, max(200, y - 420)), (xx, y - 170)], w=5, col=GREY, key=f"fs{j}")
        rocket(c.d, 540, y, -0.85, "fr", fire=abs(math.sin(c.t * 20)))
        wrect(c.d, 640, y - 40, 860, y + 40, fill=WHITE, w=5, key="ptag", off=(0, 0))
        text(c.d, 750, y, "PRICE", 64, RED, face=BRUSH)
        arrow(c.d, 640, y, 595, y, w=6, col=RED, key="parr", head=20)
    else:
        boom(c, 540, 820, 330, at=land)
        text(c.d, 540, 820, "CRASH", 130, RED, face=BRUSH)
        if c.t - land < 0.8:
            dust(c.d, 540, 960, ease((c.t - land) / 0.8), "cd")
        p = math.exp(-(c.t - land) / 0.35)
        c.camera(zoom=1 + 0.12 * p, focus=(540, 600))
    wline(c.d, [(40, 980), (1040, 984)], w=8, key="tgr")
    earth(c.d, 540, 1180, 240, "te")


def kicker(c):
    wpoly(c.d, [(-20, 800), (300, 780), (700, 805), (1100, 785), (1100, 1060), (-20, 1060)], fill=MARS, key="mground")
    for i, (x, y) in enumerate(((180, 900), (620, 950), (900, 880))):
        wblob(c.d, x, y, 60, 20, fill=(180, 70, 40), w=5, key=f"cr{i}", off=(0, 0))
    earth(c.d, 960, 300, 45, "far")
    text(c.d, 960, 380, "earth", 44, BLUE)
    son = StickPerson(470, 520, scale=0.58, name="son2")
    tw = c.cue("Mars", nth=1)
    son.draw(c.d, mood="worried" if c.t > tw else "smug", arms="up" if c.t > c.cue("WiFi") else "down", t=c.t)
    crown(c.d, 470, 470, 0.55, "kc")
    flag(c.d, 620, 795, c.t, "mf", h=170, col=GOLD)
    stamp(c, "NEVER SOLD", 540, 110, 100, at=c.cue("never"), ang=-6)
    pop(c, "the last millionaire", 540, 250, 76, at=c.cue("last"), col=(30, 120, 40), face=BRUSH)
    if c.t > tw:
        wifi(c.d, 820, 580, 1.0, "wf")
        p = back(c.at(c.cue("WiFi"), 0.3))
        if p > 0.03:
            wline(c.d, [(820 - 110 * p, 470 - 110 * p + 60), (820 + 110 * p, 470 + 110 * p + 60)], w=18, col=RED, key="wx1")
            wline(c.d, [(820 - 110 * p, 470 + 110 * p + 60), (820 + 110 * p, 470 - 110 * p + 60)], w=18, col=RED, key="wx2")
            c.once("nowifi", "bonk")
        pop(c, "no wifi", 820, 700, 70, at=c.cue("WiFi"), col=RED, face=BRUSH, sfx=None)
        c.camera(zoom=1 + 0.06 * ease(c.at(tw, 0.6)), focus=(600, 520))


def scam(c):
    stamp(c, "REALITY CHECK", 540, 90, 96, at=0.0, ang=-4, sfx="pop")
    # a phone with a dodgy message
    wrect(c.d, 330, 220, 750, 900, fill=WHITE, w=10, key="phone")
    wrect(c.d, 360, 280, 720, 820, fill=(235, 240, 250), w=5, key="screen", off=(0, 0))
    tl = c.cue("link")
    if c.t > tl:
        p = back(c.at(tl, 0.3))
        wrect(c.d, 540 - 160 * p, 330, 540 + 160 * p, 600, fill=WHITE, w=5, key="msg", off=(0, 0))
        text(c.d, 540, 390, "CLAIM YOUR", 48 * p, INK, face=BRUSH)
        text(c.d, 540, 450, "SHARE!!", 56 * p, RED, face=BRUSH)
        text(c.d, 540, 530, "click link", 44 * p, BLUE)
    tp = c.cue("pay")
    if c.t > tp:
        wrect(c.d, 400, 640, 680, 760, fill=GOLD, w=6, key="paybtn")
        text(c.d, 540, 700, "PAY FEE", 60, INK, face=BRUSH)
        # a fishing hook drops onto the pay button
        hy = lerp(-100, 600, ease(c.at(tp, 0.5)))
        wline(c.d, [(820, -20), (820, hy)], w=4, key="line")
        c.d.arc([770, hy - 10, 870, hy + 90], 0, 180, fill=INK, width=10)
        wline(c.d, [(770, hy + 40), (760, hy + 15)], w=8, key="barb")
    tc = c.cue("careful")
    if c.t > tc - 0.3:
        stamp(c, "BE CAREFUL", 540, 930, 110, at=tc - 0.3, ang=3, sfx="pop")
        c.camera(zoom=1.0 + 0.05 * ease(c.at(tc - 0.3, 0.3)), focus=(540, 540))


def cta(c):
    s = c.state
    k = StickPerson(240, 470, scale=0.7, name="kevin3")
    k.draw(c.d, mood="happy", arms="wave", t=c.t)
    son = StickPerson(420, 640, scale=0.4, name="son3")
    son.draw(c.d, mood="smug", arms="wave", t=c.t + 0.5)
    rocket(c.d, 800, 560 - 30 * math.sin(c.t * 3), 0.9, "cr", fire=abs(math.sin(c.t * 20)))
    pop(c, "what should we", 540, 90, 96)
    pop(c, "simulate next?", 540, 210, 130, at=0.4, col=BLUE, face=BRUSH)
    tt = c.cue("Tell")
    pop(c, "tell us in the comments!", 540, 900, 76, at=tt, col=RED)
    if c.t > tt:
        y = 950 + 12 * math.sin(c.t * 8)
        arrow(c.d, 540, y, 540, y + 70, w=10, col=INK, key="cta")



BIG_BILL = make_sprite(bill_sprite, 120)


def thumbnail(c):
    """The thumbnail still: a kid in a crown riding a rocket to Mars through a storm of cash. No text, no likeness."""
    d, t = c.d, c.t
    speedlines(d, 540, 560, 360, 1000, 46, "thsp", w=6)
    for i in range(18):   # stars
        x, y = (i * 263) % 1040 + 20, (i * 157) % 980 + 30
        if abs(x - 540) > 120:
            sparkle(d, x, y, 12 + 6 * (i % 3), key=f"thst{i}")
    mars(d, 900, 170, 120, "thm", city=1.0)
    earth(d, 150, 930, 80, "the")
    rocket(d, 540, 720, 1.9, "thr", fire=1.6)
    # the kid standing on the nose, crown on, arms up, very pleased
    son = StickPerson(540, 245, scale=0.56, name="thson")
    son.draw(d, mood="happy", arms="up", t=0.4)
    crown(d, 540, 178, 0.66, "thcr")
    for i in range(16):   # cash raining everywhere
        x = (i * 211 + 60) % 1000 + 40
        y = (i * 131 + 80) % 900 + 60
        if abs(x - 540) < 190 and y > 120:
            continue
        put(c.img, BIG_BILL, x, y, 1 if i % 2 else -1, 0.4 if i % 3 else -0.4)

SCENES = {"hook": hook, "news": news, "big": big, "musk": musk, "kevin": kevin, "space": space,
          "twist": twist, "kicker": kicker, "scam": scam, "cta": cta}
