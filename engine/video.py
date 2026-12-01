"""Render an episode's picture: episodes/<id>/scenes.py drawn frame by frame onto the stage.

    python -m engine.video episodes/<id>               -> renders/silent.mp4 + renders/events.json
    python -m engine.video episodes/<id> --sheet 3,9,20 -> renders/sheet.png (stills at those seconds)

Frame layout (1080 x 1920, 9:16):
    y   0-240   header: the episode question ("what if ants declared war?")
    y 250-1290  STAGE: everything a scene draws (1080 x 1040). Camera moves happen only in here.
    y 1310-1470 caption band: word-by-word captions, never covered by anything
    y 1490+     footer: a hand-drawn progress squiggle with Kevin riding it, and @squigglesim.
                YouTube's title and buttons sit over the lower part of this on Shorts, so nothing important goes here.
"""
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from . import doodle as D
from .doodle import (STAGE_W, STAGE_H, WHITE, INK, RED, YEL, F, HAND, BRUSH, back, ease, clamp, text, wline, wblob)

W, H, FPS = 1080, 1920, 30
STAGE_Y = 250
CAP_Y0, CAP_Y1 = 1310, 1470
FOOT_Y = 1560
IMPACT = {"thud", "boom", "boing", "splat", "crash"}


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


# ------------------------------------------------------------------ scene context
class Ctx:
    """What every scene function receives. See docs/Engine-API.md."""
    def __init__(self, ep, words, events):
        self.ep, self.words, self.events = ep, words, events
        self.states, self.cam = {}, None
    def setup(self, key, line, t, T, now, img):
        self.key, self.line, self.t, self.T, self.now = key, line, t, T, now
        self.img, self.d = img, ImageDraw.Draw(img)
        self.state = self.states.setdefault(key, {})
        self.cam = None
    # timing
    def cue(self, word, nth=0, key=None):
        """Seconds into THIS scene when `word` is spoken (first word that starts with it)."""
        key = key or self.key
        hits = [w for w in self.words if w["key"] == key and w["w"].lower().strip(",.?!:;\"'").startswith(word.lower())]
        if not hits:
            raise KeyError(f"cue '{word}' not found in line '{key}'")
        return hits[min(nth, len(hits) - 1)]["s"] - self.scene_start
    @property
    def scene_start(self):
        return self.now - self.t
    def at(self, when, dur=0.3):
        """0..1 progress of something that starts at local time `when` (seconds) and takes `dur`."""
        return clamp((self.t - when) / dur)
    # sound + camera hooks
    def once(self, name, sfx=None, **extra):
        """Record a sound effect the first frame something happens. Returns True on that frame."""
        if any(e["name"] == name for e in self.events):
            return False
        self.events.append({"name": name, "t": round(self.now, 3), "sfx": sfx, **extra})
        return True
    def camera(self, zoom=None, focus=None):
        """Override the camera this frame: zoom (1 = whole stage), focus (x, y) on the stage."""
        self.cam = (zoom, focus)
    def flash(self, name, color=(255, 255, 255)):
        self.once(name + ":flash", None, flash=list(color))


# ------------------------------------------------------------------ components that make their own sounds
def pop(c, s, x, y, size, at=0.0, col=INK, face=HAND, sfx="pop"):
    """Text that pops in at local time `at`."""
    if c.t < at:
        return
    c.once(f"pop:{c.key}:{s}:{x}:{y}", sfx)
    k = back((c.t - at) / 0.3)
    if k > 0.03:
        text(c.d, x, y, s, size * k, col, face)

def stamp(c, s, x, y, size=90, at=0.0, ang=-7, col=RED, sfx="thud"):
    """A red marker word, circled, slammed onto the screen (with a thud and a shake)."""
    if c.t < at:
        return
    c.once(f"stamp:{c.key}:{s}", sfx)
    sc = back((c.t - at) / 0.3)
    if sc < 0.03:
        return
    f = F(size * sc, BRUSH)
    tw = f.getlength(s)
    im = Image.new("RGBA", (int(tw + 120), int(size * sc * 2.2)), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    g.text((im.width / 2, im.height / 2), s, font=f, fill=col, anchor="mm")
    pts = D.blob_pts(im.width / 2, im.height / 2, im.width / 2 - 10, im.height / 2 - 12, "st" + s, n=30, j=0.06)
    g.line(pts + [pts[0], pts[1]], fill=col, width=max(3, int(8 * sc)), joint="curve")
    im = im.rotate(ang, expand=True, resample=Image.BICUBIC)
    c.img.paste(im, (int(x - im.width / 2), int(y - im.height / 2)), im)

def boom(c, x, y, r=200, at=0.0, flash=(255, 80, 60)):
    """An explosion burst with a boom, a flash and a shake."""
    if c.t < at:
        return
    if c.once(f"boom:{c.key}:{x}:{y}", "boom") and flash:
        c.flash(f"boom:{c.key}:{x}:{y}", flash)
    D.starburst(c.d, x, y, r, back((c.t - at) / 0.3), key=f"boom{x}{y}")

def counter(c, x, y, value, at=0.0, dur=2.6, size=120, col=INK, face=HAND, fmt="{:,}", max_w=980):
    """A number that rolls from 0 to `value` (with ticking)."""
    if c.t < at:
        return
    c.once(f"count:{c.key}:{x}:{y}", "ticks", dur=dur)
    v = value * ease((c.t - at) / dur)
    s = fmt.format(int(v) if isinstance(value, int) else v)
    text(c.d, x, y, s, D.fit(s, max_w, size, face), col, face)

def bars(c, items, x0=160, x1=920, base=880, top=300, at=0.0, dur=1.4, label_size=60):
    """Animated bar chart. items: [(label, value, colour)]. Values are drawn to scale."""
    if c.t < at:
        return
    c.once(f"bars:{c.key}", "whoosh")
    g = ease((c.t - at) / dur)
    n = len(items); vmax = max(v for _, v, _ in items) or 1
    slot = (x1 - x0) / n; bw = slot * 0.62
    for i, (lab, v, col) in enumerate(items):
        cx = x0 + slot * (i + 0.5)
        h = (base - top) * g * v / vmax
        if h > 6:
            D.wrect(c.d, cx - bw / 2, base - h, cx + bw / 2, base, fill=col, key=f"bar{i}")
        text(c.d, cx, base + 55, lab, label_size)
    return g

def checklist(c, rows, x=80, y=150, gap=170, size=80, mark="x"):
    """rows: [(label, at_time)]. Each row appears with a red X (mark='x') or a green tick (mark='tick')."""
    for i, (lab, at) in enumerate(rows):
        if c.t < at:
            continue
        c.once(f"check:{c.key}:{i}", "bonk" if mark == "x" else "ding")
        p = back((c.t - at) / 0.3); yy = y + i * gap; k = 40 * p
        D.wrect(c.d, x, yy - 60, x + 120, yy + 60, w=7, key=f"cb{i}", off=(0, 0))
        if mark == "x":
            wline(c.d, [(x + 60 - k, yy - k), (x + 60 + k, yy + k)], w=12, col=RED, key=f"cx{i}")
            wline(c.d, [(x + 60 - k, yy + k), (x + 60 + k, yy - k)], w=12, col=RED, key=f"cy{i}")
        else:
            wline(c.d, [(x + 25, yy), (x + 55, yy + 35 * p), (x + 60 + 40 * p, yy - 45 * p)], w=12, col=(40, 160, 60), key=f"ct{i}")
        text(c.d, x + 160, yy, lab, size, anchor="lm")


# ------------------------------------------------------------------ timeline + captions
def load_words(ep_dir):
    tl = json.loads((ep_dir / "audio" / "timeline.json").read_text(encoding="utf-8"))
    return tl["lines"], tl["words"], tl["total"]

def caption_chunks(words):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        txt = " ".join(words[j]["w"] for j in cur)
        last = i + 1 == len(words) or words[i + 1]["key"] != w["key"]
        if len(cur) >= 3 or len(txt) > 15 or w["w"][-1] in ".?!," or last:
            out.append(cur); cur = []
    return out

def draw_captions(d, words, chunks, T):
    c = next((c for c in chunks if words[c[0]]["s"] - 0.05 <= T <= words[c[-1]]["e"] + 0.15), None)
    if not c:
        return
    f = F(96)
    ws = [words[j]["w"].lower() for j in c]
    sp = f.getlength(" ") + 10
    wd = [f.getlength(w) for w in ws]
    tw = sum(wd) + sp * (len(ws) - 1)
    if tw > 1000:   # very long words: shrink to fit
        f = F(96 * 1000 / tw); sp *= 1000 / tw; wd = [f.getlength(w) for w in ws]; tw = 1000
    x = W / 2 - tw / 2; y = (CAP_Y0 + CAP_Y1) / 2
    for j, w, ww in zip(c, ws, wd):
        if words[j]["s"] <= T < words[j]["e"] + 0.02:
            d.polygon([(x - 12, y - 30), (x + ww + 14, y - 36), (x + ww + 10, y + 34), (x - 8, y + 30)], fill=YEL)
        d.text((x, y), w, font=f, fill=INK, anchor="lm")
        x += ww + sp


def draw_footer(d, p):
    """Progress squiggle across the bottom (Kevin rides the tip) and the channel handle under it."""
    x0, x1, y = 110, 970, FOOT_Y
    track = [(x, y + 7 * math.sin(x / 38)) for x in range(x0, x1 + 1, 12)]
    for i in range(0, len(track) - 1, 2):
        d.line([track[i], track[i + 1]], fill=(215, 215, 215), width=8)
    done = [pt for pt in track if pt[0] <= x0 + (x1 - x0) * clamp(p)]
    if len(done) > 1:
        wline(d, done, w=10, col=INK, key="foot", amp=1.5)
    hx, hy = done[-1] if done else track[0]
    wblob(d, hx, hy - 4, 30, 28, fill=WHITE, w=6, key="fkev", off=(0, 0))
    for ex in (-10, 10):
        d.ellipse([hx + ex - 4, hy - 12, hx + ex + 4, hy - 4], fill=INK)
    d.arc([hx - 10, hy - 6, hx + 10, hy + 10], 20, 160, fill=INK, width=4)
    text(d, W / 2, FOOT_Y + 85, "@squigglesim", 52, (150, 150, 150))


# ------------------------------------------------------------------ renderer
class Episode:
    def __init__(self, ep_dir):
        self.dir = Path(ep_dir).resolve()
        self.script = json.loads((self.dir / "script.json").read_text(encoding="utf-8"))
        self.lines, self.words, total = load_words(self.dir)
        self.total = total + 1.2
        spec = importlib.util.spec_from_file_location("scenes_" + self.dir.name.replace("-", "_"), self.dir / "scenes.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.scenes = mod.SCENES
        missing = [l["key"] for l in self.lines if l["key"] not in self.scenes]
        if missing:
            raise SystemExit(f"scenes.py has no scene for line(s): {missing}")
        self.events = []
        self.ctx = Ctx(self.script, self.words, self.events)
        self.chunks = caption_chunks(self.words)
        self.header = self.script.get("header", "")
        self.hide_header = set(self.script.get("hide_header_on", [self.lines[0]["key"]]))

    def bounds(self, i):
        s = self.lines[i]["start"] - 0.15
        e = self.lines[i + 1]["start"] - 0.15 if i + 1 < len(self.lines) else self.total
        return s, e - s

    def frame(self, T):
        D.BOIL = int(T * FPS) // 3
        i = 0
        for k, l in enumerate(self.lines):
            if T >= l["start"] - 0.15:
                i = k
        s, dur = self.bounds(i)
        line = self.lines[i]
        stage = Image.new("RGB", (STAGE_W, STAGE_H), WHITE)
        c = self.ctx
        c.setup(line["key"], line, T - s, dur, T, stage)
        self.scenes[line["key"]](c)
        # camera: slow push-in, overrides, pops and shakes from recent events
        z, fx, fy = 1 + 0.05 * ease(c.t / dur), STAGE_W / 2, STAGE_H / 2
        if c.cam:
            if c.cam[0]: z = c.cam[0]
            if c.cam[1]: fx, fy = c.cam[1]
        sx = sy = 0.0
        flash = None
        for e in self.events:
            dt = T - e["t"]
            if dt < 0 or dt > 0.6:
                continue
            if e.get("sfx") in IMPACT and dt < 0.5:
                a = 22 * math.exp(-dt / 0.12)
                sx += a * math.sin(dt * 90); sy += a * math.cos(dt * 77)
            if e.get("sfx") == "pop" and dt < 0.3:
                z += 0.03 * math.exp(-dt / 0.08)
            if e.get("flash") and dt < 0.15:
                flash = (tuple(e["flash"]), 0.55 * (1 - dt / 0.15))
        w, h = STAGE_W / z, STAGE_H / z
        x0 = clamp(fx - w / 2 + sx, -30, STAGE_W - w + 30); y0 = clamp(fy - h / 2 + sy, -30, STAGE_H - h + 30)
        stage = stage.transform((STAGE_W, STAGE_H), Image.EXTENT, (x0, y0, x0 + w, y0 + h), Image.BILINEAR, fillcolor=WHITE)
        if flash:
            stage = Image.blend(stage, Image.new("RGB", stage.size, flash[0]), flash[1])
        frame = Image.new("RGB", (W, H), WHITE)
        frame.paste(stage, (0, STAGE_Y))
        d = ImageDraw.Draw(frame)
        if self.header and line["key"] not in self.hide_header:
            size = D.fit(self.header, 900, 64)
            text(d, W / 2, 155, self.header, size)
            hw = F(size).getlength(self.header) / 2
            wline(d, [(W / 2 - hw, 203), (W / 2 + hw, 200)], w=6, col=RED, key="hdr")
        d.rounded_rectangle([0, CAP_Y0, W, CAP_Y1], radius=0, fill=WHITE)
        draw_captions(d, self.words, self.chunks, T)
        draw_footer(d, T / self.total)
        return frame

    def render(self, out=None):
        out = out or self.dir / "renders" / "silent.mp4"
        out.parent.mkdir(exist_ok=True)
        n = int(self.total * FPS)
        ff = subprocess.Popen([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                               "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
        for i in range(n):
            ff.stdin.write(self.frame(i / FPS).tobytes())
            if i % 300 == 0:
                print(json.dumps({"event": "progress", "frame": i, "of": n}), flush=True)
        ff.stdin.close(); ff.wait()
        (self.dir / "renders" / "events.json").write_text(json.dumps(self.events, indent=1), encoding="utf-8")
        print(json.dumps({"event": "done", "file": str(out), "seconds": round(self.total, 2)}), flush=True)

    def sheet(self, marks):
        out = []
        n = int(self.total * FPS)
        for i in range(n):
            T = i / FPS
            im = self.frame(T)
            if any(abs(T - m) < 0.5 / FPS for m in marks):
                out.append(im.resize((360, 640)))
            if T > max(marks):
                break
        s = Image.new("RGB", (360 * len(out), 640), WHITE)
        for i, im in enumerate(out):
            s.paste(im, (i * 360, 0))
        p = self.dir / "renders" / "sheet.png"; p.parent.mkdir(exist_ok=True); s.save(p)
        print(json.dumps({"event": "sheet", "file": str(p)}))


if __name__ == "__main__":
    ep = Episode(sys.argv[1])
    if len(sys.argv) > 3 and sys.argv[2] == "--sheet":
        ep.sheet([float(x) for x in sys.argv[3].split(",")])
    else:
        ep.render()
