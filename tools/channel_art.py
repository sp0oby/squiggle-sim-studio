"""Channel art in the show's doodle style: profile picture, banner, video watermark.

    .venv\\Scripts\\python.exe tools/channel_art.py      -> brand/art/profile.png, banner.png, watermark.png, banner_preview.png
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import doodle as D  # noqa: E402
from engine.doodle import (INK, RED, WHITE, YEL, ORANGE, BRUSH, HAND, wline, wblob, wrect, wpoly, text, F, StickPerson,  # noqa: E402
                           starburst, ant_sprites, put, flag, crown, sparkle, speedlines)

OUT = ROOT / "brand" / "art"
NAME, TAG = "squiggle sim", "a new \"what if\" every day. we simulate it."


def kevin_head(d, cx, cy, r, mood="panic", w=None):
    w = w or max(6, r * 0.11)
    wblob(d, cx, cy, r, r * 0.93, fill=WHITE, w=w, key="kh", off=(0, 0))
    e1, e2 = (cx - r * 0.34, cy - r * 0.17), (cx + r * 0.32, cy - r * 0.22)
    if mood == "panic":
        for i, (ex, ey) in enumerate((e1, e2)):
            wblob(d, ex, ey, r * 0.27, r * 0.27, fill=WHITE, w=w * 0.7, key=f"ke{i}", off=(0, 0))
            d.ellipse([ex - r * 0.06, ey - r * 0.06, ex + r * 0.06, ey + r * 0.06], fill=INK)
        wblob(d, cx, cy + r * 0.48, r * 0.17, r * 0.22, fill=INK, w=w * 0.6, key="km", off=(0, 0))
    else:
        for i, (ex, ey) in enumerate((e1, e2)):
            wblob(d, ex, ey, r * 0.09, r * 0.09, fill=INK, w=4, key=f"kd{i}")
        d.arc([cx - r * 0.4, cy + r * 0.05, cx + r * 0.4, cy + r * 0.55], 20, 160, fill=INK, width=int(w * 0.8))


def profile(s=2):
    S = 800 * s
    im = Image.new("RGB", (S, S), YEL)
    d = ImageDraw.Draw(im)
    speedlines(d, S / 2, S / 2, S * 0.40, S * 0.75, 34, "pf", w=7 * s)
    kevin_head(d, S / 2, S * 0.53, S * 0.33, "panic", w=16 * s)
    text(d, S * 0.80, S * 0.22, "?", 230 * s, RED, BRUSH)
    wblob(d, S * 0.83, S * 0.71, 7 * s, 11 * s, fill=(90, 170, 255), w=4 * s, key="sweat")
    return im.resize((800, 800), Image.LANCZOS)


def watermark(s=2):
    S = 150 * s
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, S - 4, S - 4], fill=YEL + (255,))
    kevin_head(d, S / 2, S * 0.53, S * 0.33, "panic", w=6 * s)
    return im.resize((150, 150), Image.LANCZOS)


def house(d, x, y, k, key):
    wrect(d, x - 60 * k, y - 40 * k, x + 60 * k, y + 50 * k, fill=(250, 230, 200), w=7 * k, key=key + "w")
    wpoly(d, [(x - 75 * k, y - 38 * k), (x, y - 100 * k), (x + 75 * k, y - 38 * k)], fill=RED, w=7 * k, key=key + "r")
    wrect(d, x - 15 * k, y + 5 * k, x + 15 * k, y + 50 * k, fill=(150, 95, 50), w=5 * k, key=key + "d")

def car(d, x, y, k, key):
    wrect(d, x - 80 * k, y - 20 * k, x + 80 * k, y + 25 * k, fill=(70, 105, 190), w=7 * k, key=key + "b")
    wrect(d, x - 45 * k, y - 55 * k, x + 35 * k, y - 20 * k, fill=(200, 225, 255), w=6 * k, key=key + "t")
    for i, dx in enumerate((-48, 48)):
        wblob(d, x + dx * k, y + 30 * k, 20 * k, 20 * k, fill=INK, w=5 * k, key=f"{key}wh{i}")

def chicken(d, x, y, k, key):
    for i, dx in enumerate((-18, 18)):
        wline(d, [(x + dx * k, y + 50 * k), (x + dx * k, y + 95 * k), (x + dx * k + 18 * k, y + 100 * k)], w=6 * k, col=ORANGE, key=f"{key}l{i}")
    wblob(d, x, y, 75 * k, 60 * k, fill=WHITE, w=8 * k, key=key + "b", off=(0, 0))
    wblob(d, x + 60 * k, y - 60 * k, 34 * k, 32 * k, fill=WHITE, w=7 * k, key=key + "h", off=(0, 0))
    wpoly(d, [(x + 90 * k, y - 66 * k), (x + 120 * k, y - 56 * k), (x + 90 * k, y - 46 * k)], fill=ORANGE, w=5 * k, key=key + "bk")
    for i, dx in enumerate((-12, 4, 20)):
        wblob(d, x + (52 + dx) * k, y - 96 * k, 11 * k, 13 * k, fill=RED, w=4 * k, key=f"{key}c{i}")
    d.ellipse([x + 62 * k, y - 70 * k, x + 72 * k, y - 60 * k], fill=INK)

def floaty(d, x, y, k, key):
    """little lines under something floating (gravity off)"""
    for i in range(3):
        wline(d, [(x - 40 * k + i * 40 * k, y), (x - 30 * k + i * 40 * k, y + 30 * k)], w=5 * k, key=f"{key}f{i}")

def squiggle(d, y, W, k, key, amp=34):
    pts = [(x, y + amp * k * math.sin(x / (38 * k))) for x in range(-20, int(W) + 40, int(8 * k))]
    d.line(pts, fill=INK, width=int(8 * k), joint="curve")

def banner(s=1):
    W, H = 2560 * s, 1440 * s
    im = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(im)
    cx, cy = W / 2, H / 2
    y0, y1 = cy - 211 * s, cy + 211 * s          # the strip every device shows (desktop: full width of it)
    # TV-only top and bottom: squiggles, question marks, things floating away (gravity is off)
    squiggle(d, y0 - 120 * s, W, s, "sqt"); squiggle(d, y1 + 120 * s, W, s, "sqb")
    for i, (qx, qy, sz) in enumerate(((180, 160, 120), (700, 120, 90), (1900, 150, 110), (2420, 130, 90), (420, 1290, 100), (2150, 1300, 120))):
        text(d, qx * s, qy * s, "?", sz * s, RED, BRUSH)
    car(d, 1250 * s, 170 * s, 1.0 * s, "tvcar"); floaty(d, 1250 * s, 230 * s, s, "tvcf")
    house(d, 1250 * s, 1290 * s, 0.9 * s, "tvh")
    # desktop strip, left: the moon is a pizza now
    wblob(d, 260 * s, cy, 150 * s, 150 * s, fill=(245, 200, 90), w=10 * s, key="pz")
    for i, (px, py) in enumerate(((-55, -50), (50, -20), (-20, 60), (70, 75), (-80, 30))):
        wblob(d, 260 * s + px * s, cy + py * s, 27 * s, 27 * s, fill=RED, w=5 * s, key=f"pp{i}")
    # desktop strip, right: a chicken the size of a house
    chicken(d, W - 280 * s, cy + 10 * s, 1.35 * s, "ck")
    # centre (every device): logo, tagline, Kevin as everything floats away around him
    tx = cx - 235 * s
    text(d, tx, cy - 55 * s, NAME, 240 * s, INK, BRUSH)
    tw = F(240 * s, BRUSH).getlength(NAME)
    wline(d, [(tx - tw / 2, cy + 70 * s), (tx - tw / 4, cy + 56 * s), (tx + tw / 4, cy + 78 * s), (tx + tw / 2, cy + 62 * s)],
          w=13 * s, col=RED, key="ul")
    text(d, tx, cy + 145 * s, TAG, 66 * s, INK, HAND)
    k = StickPerson(cx + 560 * s, cy - 110 * s, 0.62 * s, "kevin")
    speedlines(d, cx + 560 * s, cy, 200 * s, 255 * s, 14, "ks", w=5 * s)
    k.draw(d, mood="panic", arms="up", t=0.2)
    house(d, cx + 720 * s, cy - 120 * s, 0.55 * s, "hh"); floaty(d, cx + 720 * s, cy - 80 * s, 0.6 * s, "hf")
    text(d, cx + 400 * s, cy - 150 * s, "?", 110 * s, RED, BRUSH)
    return im.resize((2560, 1440), Image.LANCZOS) if s != 1 else im


def preview(b):
    """Banner with the safe areas marked, to check what each device shows."""
    p = b.copy(); d = ImageDraw.Draw(p)
    cx, cy = 1280, 720
    for (w, h, col) in ((1546, 423, (0, 160, 0)), (2560, 423, (0, 0, 220)), (2560, 1440, (220, 0, 0))):
        d.rectangle([cx - w / 2, cy - h / 2, cx + w / 2 - 1, cy + h / 2 - 1], outline=col, width=5)
    return p.resize((1280, 720))


# ---------------------------------------------------------------- banner options (A, B, C)
def phone_dead(d, x, y, k, key):
    wrect(d, x - 45 * k, y - 80 * k, x + 45 * k, y + 80 * k, fill=WHITE, w=7 * k, key=key + "p", off=(0, 0))
    wrect(d, x - 20 * k, y - 15 * k, x + 18 * k, y + 15 * k, w=5 * k, key=key + "b", off=(0, 0))
    wline(d, [(x - 12 * k, y + 20 * k), (x + 10 * k, y - 20 * k)], w=5 * k, col=RED, key=key + "x")

def brick(d, x, y, k, key):
    wrect(d, x - 70 * k, y - 30 * k, x + 70 * k, y + 30 * k, fill=RED, w=7 * k, key=key + "r")
    for i, dx in enumerate((-40, 0, 40)):
        wrect(d, x + dx * k - 14 * k, y - 48 * k, x + dx * k + 14 * k, y - 30 * k, fill=RED, w=5 * k, key=f"{key}s{i}")

def highlight(d, x0, y0, x1, y1):
    d.polygon([(x0, y0 + 10), (x1, y0 - 6), (x1 - 12, y1 + 4), (x0 + 8, y1 - 6)], fill=YEL)

def banner_A():
    """sketchbook: the strip packed edge to edge with what-ifs, logo on a highlighter swipe"""
    W, H = 2560, 1440; im = Image.new("RGB", (W, H), WHITE); d = ImageDraw.Draw(im); cx, cy = W / 2, H / 2
    wblob(d, 150, cy - 40, 120, 120, fill=(245, 200, 90), w=9, key="pz")
    for i, (px, py) in enumerate(((-45, -40), (40, -15), (-15, 50), (55, 60))):
        wblob(d, 150 + px, cy - 40 + py, 22, 22, fill=RED, w=4, key=f"pp{i}")
    phone_dead(d, 395, cy + 30, 1.1, "ph"); house(d, 600, cy - 70, 0.8, "h1"); floaty(d, 600, cy - 20, 0.7, "f1")
    brick(d, 610, cy + 140, 0.9, "br"); starburst(d, 2170, cy - 95, 90, 1.0, key="sb")
    chicken(d, 2420, cy + 20, 1.0, "ck"); car(d, 2180, cy + 120, 0.85, "c1")
    for i, (qx, qy, sz) in enumerate(((290, cy - 150, 90), (790, cy - 130, 80), (1800, cy - 150, 90), (2330, cy - 150, 80))):
        text(d, qx, qy, "?", sz, RED, BRUSH)
    tw = F(250, BRUSH).getlength(NAME)
    highlight(d, cx - tw / 2 - 40, cy - 95, cx + tw / 2 + 40, cy + 40)
    text(d, cx, cy - 35, NAME, 250, INK, BRUSH)
    text(d, cx, cy + 135, TAG, 62, INK, HAND)
    return im

def banner_B():
    """big type: one huge wordmark, a highlighter swipe, Kevin peeking over it. Nothing else."""
    W, H = 2560, 1440; im = Image.new("RGB", (W, H), WHITE); d = ImageDraw.Draw(im); cx, cy = W / 2, H / 2
    for yy in (cy - 330, cy + 330):
        squiggle(d, yy, W, 1, f"sq{yy}", amp=30)
    size = 290; tw = F(size, BRUSH).getlength(NAME)
    x0 = cx - 80
    highlight(d, x0 - tw / 2 - 30, cy - 70, x0 + tw / 2 + 30, cy + 70)
    text(d, x0, cy - 45, NAME, size, INK, BRUSH)
    text(d, x0, cy + 170, "what if...?  we simulate it.", 64, INK, HAND)
    k = StickPerson(x0 + tw / 2 + 120, cy - 120, 0.28, "kv"); k.draw(d, mood="worried", arms="wave", t=0.4)
    text(d, x0 + tw / 2 + 210, cy - 140, "?", 120, RED, BRUSH)
    return im

def banner_C():
    """yellow burst: the profile picture's world, Kevin mid-panic in the middle of the chaos"""
    W, H = 2560, 1440; im = Image.new("RGB", (W, H), YEL); d = ImageDraw.Draw(im); cx, cy = W / 2, H / 2
    speedlines(d, cx, cy, 420, 1500, 70, "cb", w=8)
    d.rounded_rectangle([cx - 760, cy - 190, cx + 760, cy + 190], radius=40, fill=YEL)
    tw = F(260, BRUSH).getlength(NAME)
    x0 = cx - 170
    text(d, x0, cy - 50, NAME, 260, INK, BRUSH)
    text(d, x0, cy + 145, TAG, 62, INK, HAND)
    kevin_head(d, cx + 590, cy - 15, 115, "panic", w=12)
    text(d, cx + 700, cy - 130, "?", 130, RED, BRUSH)
    return im

def crops(im):
    """what a desktop (full-width strip) and a phone (safe area) actually show"""
    cx, cy = 1280, 720
    desk = im.crop((0, cy - 211, 2560, cy + 211)).resize((1280, 211))
    phone = im.crop((cx - 773, cy - 211, cx + 773, cy + 211)).resize((773, 211))
    return desk, phone

def compare():
    D.BOIL = 0
    rows = []
    for name, fn in (("A", banner_A), ("B", banner_B), ("C", banner_C)):
        im = fn(); im.save(OUT / f"banner_{name}.png")
        desk, phone = crops(im); rows.append((name, desk, phone))
    sheet = Image.new("RGB", (1280, 3 * (211 + 211 + 70)), WHITE); g = ImageDraw.Draw(sheet); y = 0
    for name, desk, phone in rows:
        g.text((10, y + 8), f"option {name}: desktop", font=F(36), fill=INK); y += 50
        sheet.paste(desk, (0, y)); y += 216
        g.text((10, y), "phone", font=F(28), fill=(120, 120, 120)); sheet.paste(phone, (120, y)); y += 226
    sheet.crop((0, 0, 1280, y)).save(OUT / "banner_options.png")


# ---------------------------------------------------------------- Dec 2026 reboot: the deranged look
TAG2 = "unsettling true facts. in doodles."

def _grain_vignette(im, strength=150):
    import numpy as np
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    vig = (np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6 * strength).astype(np.uint8)
    g = np.random.default_rng(7)
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = g.integers(0, 2, (h, w), dtype=np.uint8) * 255
    rgba[..., 3] = (g.random((h, w)) < 0.07).astype(np.uint8) * 26
    dark = vig > 0
    rgba[dark, 0:3] = np.array([28, 24, 18], np.uint8)
    rgba[dark, 3] = np.maximum(rgba[dark, 3], vig[dark])
    return Image.alpha_composite(im.convert("RGBA"), Image.fromarray(rgba, "RGBA")).convert("RGB")

def stare_head(d, cx, cy, r, w=None):
    w = w or max(6, r * 0.11)
    wblob(d, cx, cy, r, r * 0.93, fill=WHITE, w=w, key="sh", off=(0, 0))
    for i, (ex, ey) in enumerate(((cx - r * 0.36, cy - r * 0.18), (cx + r * 0.33, cy - r * 0.22))):
        wblob(d, ex, ey, r * 0.33, r * 0.33, fill=WHITE, w=w * 0.7, key=f"se{i}", off=(0, 0))
        d.ellipse([ex - r * 0.05, ey - r * 0.05, ex + r * 0.05, ey + r * 0.05], fill=INK)
    wline(d, [(cx - r * 0.12, cy + r * 0.5), (cx + r * 0.12, cy + r * 0.51)], w=w * 0.6, key="smo")

def _hairs(d, box, n, seed, s=1):
    import random
    g = random.Random(seed)
    x0, y0, x1, y1 = box
    for i in range(n):
        x, y = g.uniform(x0, x1), g.uniform(y0, y1)
        L = g.uniform(30, 60) * s
        a = g.uniform(0, 3.14)
        pts = [(x + math.cos(a) * (k - 4) * L / 8 + math.sin(k * 1.4 + i) * 6 * s * -math.sin(a),
                y + math.sin(a) * (k - 4) * L / 8 + math.sin(k * 1.4 + i) * 6 * s * math.cos(a)) for k in range(9)]
        wline(d, pts, w=max(3, 4 * s), col=(52, 36, 24), key=f"hr{seed}{i}", amp=1.0)

def profile_deranged(s=2):
    S = 800 * s
    im = Image.new("RGB", (S, S), D.PAPER_DERANGED)
    d = ImageDraw.Draw(im)
    stare_head(d, S / 2, S / 2, S * 0.34, w=14 * s)
    return _grain_vignette(im.resize((800, 800), Image.LANCZOS), 120)

def banner_deranged(s=2):
    W, H = 2560 * s, 1440 * s
    cx, cy = W / 2, H / 2
    im = Image.new("RGB", (W, H), D.PAPER_DERANGED)
    d = ImageDraw.Draw(im)
    # hair creeping in from both ends of the desktop strip
    _hairs(d, (0, cy - 200 * s, 520 * s, cy + 200 * s), 60, 1, s)
    _hairs(d, (W - 700 * s, cy - 200 * s, W, cy + 200 * s), 70, 2, s)
    tx = cx - 200 * s
    text(d, tx, cy - 50 * s, NAME, 230 * s, INK, BRUSH)
    tw = F(230 * s, BRUSH).getlength(NAME)
    wline(d, [(tx - tw / 2, cy + 68 * s), (tx - tw / 4, cy + 58 * s), (tx + tw / 4, cy + 76 * s), (tx + tw / 2, cy + 62 * s)],
          w=12 * s, col=RED, key="ul2")
    text(d, tx, cy + 140 * s, TAG2, 64 * s, INK, HAND)
    stare_head(d, cx + 470 * s, cy - 10 * s, 150 * s, w=12 * s)
    im = im.resize((2560, 1440), Image.LANCZOS)
    return _grain_vignette(im, 110)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    D.BOIL = 0
    if "--deranged" in sys.argv:   # Dec 2026 reboot look
        profile_deranged().save(OUT / "profile_deranged.png")
        b = banner_deranged(); b.save(OUT / "banner_deranged.png"); preview(b).save(OUT / "banner_deranged_preview.png")
        print("saved profile_deranged.png, banner_deranged.png, banner_deranged_preview.png"); sys.exit()
    if "--options" in sys.argv:
        compare(); print("saved banner_A/B/C.png + banner_options.png"); sys.exit()
    profile().save(OUT / "profile.png")
    watermark().save(OUT / "watermark.png")
    b = banner_C(); b.save(OUT / "banner.png")   # option C, chosen by the owner
    preview(b).save(OUT / "banner_preview.png")
    print("saved:", ", ".join(p.name for p in sorted(OUT.glob("*.png"))))
