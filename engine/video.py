"""Render an episode's picture: episodes/<id>/scenes.py drawn frame by frame onto the stage.

    python -m engine.video episodes/<id>               -> renders/silent.mp4 + renders/events.json
    python -m engine.video episodes/<id> --sheet 3,9,20 -> renders/sheet.png (stills at those seconds)
    python -m engine.video episodes/<id> --workers 6    -> same as the first, rendered in parallel chunks (long videos)

Weekly long videos (script.json "format": "long") use a 1920 x 1080 (16:9) frame instead:
    x 24-1104, y 20-1060  STAGE: the same 1080 x 1040 stage, so scenes are written exactly the same way
    x 1140-1896           side panel: title, chapter card (line "chapter"), board (line "board" + "board_at":
                          steps, a ranking or a scoreboard), captions, progress squiggle

Frame layout (1080 x 1920, 9:16):
    y   0-240   header: the episode question ("what if ants declared war?")
    y 250-1290  STAGE: everything a scene draws (1080 x 1040). Camera moves happen only in here.
    y 1310-1470 caption band: word-by-word captions, never covered by anything
    y 1490+     footer: a hand-drawn progress squiggle with Kevin riding it, and @squigglesim.
                YouTube's title and buttons sit over the lower part of this on Shorts, so nothing important goes here.
"""
import importlib.util
import json
import os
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
LW, LH = 1920, 1080              # long-form frame
L_STAGE = (24, 20)               # where the stage sits in it
PANEL_X0, PANEL_X1 = 1140, 1896


def stage_box(script):
    """(x0, y0, x1, y1) of the stage inside a frame of this episode."""
    if script.get("format") == "long":
        return (L_STAGE[0], L_STAGE[1], L_STAGE[0] + STAGE_W, L_STAGE[1] + STAGE_H)
    return (0, STAGE_Y, STAGE_W, STAGE_Y + STAGE_H)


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


def draw_captions_box(d, words, chunks, T, cx, cy, maxw, size):
    c = next((c for c in chunks if words[c[0]]["s"] - 0.05 <= T <= words[c[-1]]["e"] + 0.15), None)
    if not c:
        return
    f = F(size)
    ws = [words[j]["w"].lower() for j in c]
    sp = f.getlength(" ") + 8
    wd = [f.getlength(w) for w in ws]
    tw = sum(wd) + sp * (len(ws) - 1)
    if tw > maxw:
        f = F(size * maxw / tw); sp *= maxw / tw; wd = [f.getlength(w) for w in ws]; tw = maxw
    x = cx - tw / 2
    for j, w, ww in zip(c, ws, wd):
        if words[j]["s"] <= T < words[j]["e"] + 0.02:
            d.polygon([(x - 10, cy - 26), (x + ww + 12, cy - 31), (x + ww + 8, cy + 29), (x - 6, cy + 26)], fill=YEL)
        d.text((x, cy), w, font=f, fill=INK, anchor="lm")
        x += ww + sp


def draw_progress(d, p, x0, x1, y):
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


def draw_panel(d, ep, line_i, T):
    """Right-hand panel of a long video: title, chapter card, board, captions, progress."""
    x0, x1 = PANEL_X0, PANEL_X1
    cx, pw = (x0 + x1) / 2, x1 - x0
    wline(d, [(x0 - 18, 30), (x0 - 22, 540), (x0 - 18, 1050)], w=5, col=INK, key="pdiv", amp=2)
    title = ep.header or ""
    if title:
        size = D.fit(title, pw - 20, 58)
        text(d, cx, 66, title, size)
        hw = F(size).getlength(title) / 2
        wline(d, [(cx - hw, 108), (cx + hw, 105)], w=6, col=RED, key="phdr")
    chapter = board = None; at = -1
    for l in ep.script_lines[: line_i + 1]:
        if "chapter" in l: chapter = l["chapter"]
        if "board" in l: board = l["board"]
        if "board_at" in l: at = l["board_at"]
    if chapter:
        size = D.fit(chapter.upper(), pw - 70, 74, BRUSH)
        bw = F(size, BRUSH).getlength(chapter.upper()) / 2 + 34
        d.polygon([(cx - bw, 150), (cx + bw, 142), (cx + bw - 6, 150 + size + 34), (cx - bw + 4, 156 + size + 34)], fill=YEL)
        text(d, cx, 150 + (size + 34) / 2, chapter.upper(), size, INK, BRUSH)
    if board:
        top, bot = 300, 790
        n = len(board); gap = min(96, (bot - top) / max(1, n))
        size = min(60, int(gap * 0.62))
        for k, item in enumerate(board):
            y = top + gap * (k + 0.5)
            col = INK if k <= at or at < 0 else (175, 175, 175)
            if k == at:
                fw = F(size).getlength(item)
                d.polygon([(x0 + 40, y - size * 0.62), (x0 + 70 + min(fw, pw - 110), y - size * 0.7),
                           (x0 + 66 + min(fw, pw - 110), y + size * 0.62), (x0 + 44, y + size * 0.58)], fill=YEL)
            fsz = size if F(size).getlength(item) <= pw - 110 else D.fit(item, pw - 110, size)
            text(d, x0 + 56, y, item, fsz, col, anchor="lm")
            if at >= 0 and k < at:
                wline(d, [(x0 + 8, y), (x0 + 22, y + 14), (x0 + 42, y - 16)], w=7, col=(40, 160, 60), key=f"pb{k}")
    d.rectangle([x0 - 4, 830, x1, 975], fill=WHITE)
    draw_captions_box(d, ep.words, ep.chunks, T, cx, 900, pw - 30, 74)
    draw_progress(d, T / ep.total, x0 + 30, x1 - 30, 1020)
    text(d, x1 - 4, 1062, "@squigglesim", 30, (160, 160, 160), anchor="rm")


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
        self.long = self.script.get("format") == "long"
        self.W, self.H = (LW, LH) if self.long else (W, H)
        self.script_lines = self.script["lines"]
        self.line_index = {l["key"]: k for k, l in enumerate(self.script_lines)}
        self.look = self.script.get("look", "")
        self.bg = D.PAPER_DERANGED if self.look == "deranged" else WHITE
        self._grain = None

    def _finish(self, frame):
        """"look": "deranged": film grain that crawls (changes 10 times a second) and a dark vignette."""
        if self.look != "deranged":
            return frame
        if self._grain is None or self._grain[0].size != frame.size:
            import numpy as _np
            w, h = frame.size
            yy, xx = _np.mgrid[0:h, 0:w].astype(_np.float32)
            r = _np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
            vig = (_np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6 * 150).astype(_np.uint8)
            g = _np.random.default_rng(7)
            layers = []
            for _ in range(4):
                n = g.integers(0, 2, (h, w), dtype=_np.uint8) * 255
                a = (g.random((h, w)) < 0.07).astype(_np.uint8) * 26
                rgba = _np.zeros((h, w, 4), _np.uint8)
                rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = n
                rgba[..., 3] = _np.maximum(a, 0)
                dark = vig > 0
                rgba[dark, 0:3] = (rgba[dark, 0:3] * 0.0).astype(_np.uint8) + _np.array([28, 24, 18], _np.uint8)
                rgba[dark, 3] = _np.maximum(rgba[dark, 3], vig[dark])
                layers.append(Image.fromarray(rgba, "RGBA"))
            self._grain = layers
        ov = self._grain[D.BOIL % len(self._grain)]
        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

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
        stage = Image.new("RGB", (STAGE_W, STAGE_H), self.bg)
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
        stage = stage.transform((STAGE_W, STAGE_H), Image.EXTENT, (x0, y0, x0 + w, y0 + h), Image.BILINEAR, fillcolor=self.bg)
        if flash:
            stage = Image.blend(stage, Image.new("RGB", stage.size, flash[0]), flash[1])
        if self.long:
            frame = Image.new("RGB", (LW, LH), self.bg)
            frame.paste(stage, L_STAGE)
            d = ImageDraw.Draw(frame)
            d.rectangle([L_STAGE[0] - 2, L_STAGE[1] - 2, L_STAGE[0] + STAGE_W + 1, L_STAGE[1] + STAGE_H + 1], outline=(230, 230, 230), width=2)
            draw_panel(d, self, self.line_index.get(line["key"], i), T)
            return self._finish(frame)
        frame = Image.new("RGB", (W, H), self.bg)
        frame.paste(stage, (0, STAGE_Y))
        d = ImageDraw.Draw(frame)
        if self.header and line["key"] not in self.hide_header:
            size = D.fit(self.header, 900, 64)
            text(d, W / 2, 155, self.header, size)
            hw = F(size).getlength(self.header) / 2
            wline(d, [(W / 2 - hw, 203), (W / 2 + hw, 200)], w=6, col=RED, key="hdr")
        d.rounded_rectangle([0, CAP_Y0, W, CAP_Y1], radius=0, fill=self.bg)
        draw_captions(d, self.words, self.chunks, T)
        draw_footer(d, T / self.total)
        return self._finish(frame)

    def render(self, out=None, f0=0, f1=None, events_out=None, quiet=False, threads=0):
        out = Path(out or self.dir / "renders" / "silent.mp4")
        out.parent.mkdir(exist_ok=True)
        n = int(self.total * FPS)
        f1 = n if f1 is None else min(f1, n)
        errlog = out.with_suffix(".ffmpeg.log")
        with open(errlog, "wb") as el:
            ff = subprocess.Popen([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.W}x{self.H}",
                                   "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                                   "-threads", str(threads), "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE, stderr=el)
            try:
                for i in range(f0, f1):
                    self._last_t = i / FPS
                    frame = self.frame(i / FPS).tobytes()
                    try:
                        ff.stdin.write(frame)
                    except OSError:   # the encoder died: say why, instead of a bare "Invalid argument"
                        ff.wait()
                        why = errlog.read_text(errors="replace").strip()[-400:] or f"exit code {ff.returncode}, no message (often: out of memory)"
                        raise RuntimeError(f"the video encoder stopped: {why}") from None
                    if i % 300 == 0 and not quiet:
                        print(json.dumps({"event": "progress", "frame": i, "of": n}), flush=True)
            finally:
                try:
                    ff.stdin.close()
                except OSError:
                    pass
                ff.wait()
        if ff.returncode != 0:
            raise RuntimeError(f"the video encoder failed: {errlog.read_text(errors='replace').strip()[-400:]}")
        errlog.unlink(missing_ok=True)
        (Path(events_out) if events_out else self.dir / "renders" / "events.json").write_text(json.dumps(self.events, indent=1), encoding="utf-8")
        if not quiet:
            print(json.dumps({"event": "done", "file": str(out), "seconds": round(self.total, 2)}), flush=True)

    def render_parallel(self, workers):
        """Split at scene boundaries (so every scene renders whole, in one process), render chunks in parallel, join."""
        import concurrent.futures as cf
        n = int(self.total * FPS)
        cuts = [0] + [int(round((l["start"] - 0.15) * FPS)) for l in self.lines[1:]] + [n]
        per = n / workers
        bounds, start = [], 0
        for c in cuts[1:]:
            if c - start >= per or c == n:
                bounds.append((start, c)); start = c
        tmp = self.dir / "renders" / "_parts"
        if tmp.exists():   # start clean: leftovers from a failed render must not be reused
            for p in tmp.iterdir():
                p.unlink()
        tmp.mkdir(parents=True, exist_ok=True)
        # Each worker runs Python + its own encoder, so cap both: too many at once runs the PC out of memory.
        cores = os.cpu_count() or 2
        procs = max(1, min(workers, len(bounds), 10, cores))
        threads = max(1, min(4, cores // procs))
        jobs = [(str(self.dir), str(tmp / f"p{k:03d}.mp4"), a, b, str(tmp / f"e{k:03d}.json"), threads) for k, (a, b) in enumerate(bounds)]
        done, errors = 0, []
        with cf.ProcessPoolExecutor(max_workers=procs) as ex:
            for res in ex.map(_render_part, jobs):
                done += 1
                if isinstance(res, dict):
                    errors.append(res)
                print(json.dumps({"event": "progress", "part": done, "of": len(jobs)}), flush=True)
        if errors:   # try each failed part once more, alone (a part that failed for lack of memory usually works now)
            retry = [e for e in errors]
            errors = []
            for e in retry:
                res = _render_part(jobs[e["part"]])
                if isinstance(res, dict):
                    errors.append(res)
                else:
                    print(json.dumps({"event": "progress", "retried_part": e["part"], "ok": True}), flush=True)
        if errors:
            e = min(errors, key=lambda r: r["t"])
            print(json.dumps({"event": "error", "scene": e["scene"], "t": e["t"],
                              "msg": f"Scene '{e['scene']}' crashed at {e['t']:.2f} s: {e['error']}", "trace": e["trace"]}), flush=True)
            sys.exit(1)
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{Path(j[1]).name}'\n" for j in jobs), encoding="utf-8")
        out = self.dir / "renders" / "silent.mp4"
        subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
        events = []
        for j in jobs:
            events += json.loads(Path(j[4]).read_text(encoding="utf-8"))
        (self.dir / "renders" / "events.json").write_text(json.dumps(sorted(events, key=lambda e: e["t"]), indent=1), encoding="utf-8")
        for p in tmp.iterdir():
            p.unlink()
        tmp.rmdir()
        print(json.dumps({"event": "done", "file": str(out), "seconds": round(self.total, 2), "parts": len(jobs)}), flush=True)

    def still(self, T):
        """One frame at time T without rendering the whole video first: plays only T's scene up to T."""
        i = 0
        for k, l in enumerate(self.lines):
            if T >= l["start"] - 0.15:
                i = k
        s0 = self.lines[i]["start"] - 0.15
        f = max(0, int(s0 * FPS))
        im = None
        while f / FPS <= T + 1e-6:
            im = self.frame(f / FPS); f += 1
        return im

    def sheet(self, marks):
        tw, th = (640, 360) if self.long else (360, 640)
        out = []
        if self.long:   # long videos: play only each mark's own scene
            out = [self.still(m).resize((tw, th)) for m in sorted(marks)]
        else:
            n = int(self.total * FPS)
            for i in range(n):
                T = i / FPS
                im = self.frame(T)
                if any(abs(T - m) < 0.5 / FPS for m in marks):
                    out.append(im.resize((tw, th)))
                if T > max(marks):
                    break
        if self.long and len(out) > 3:   # 2 rows
            cols = (len(out) + 1) // 2
            s = Image.new("RGB", (tw * cols, th * 2), WHITE)
            for i, im in enumerate(out):
                s.paste(im, ((i % cols) * tw, (i // cols) * th))
            p = self.dir / "renders" / "sheet.png"; p.parent.mkdir(exist_ok=True); s.save(p)
            print(json.dumps({"event": "sheet", "file": str(p)})); return
        s = Image.new("RGB", (tw * len(out), th), WHITE)
        for i, im in enumerate(out):
            s.paste(im, (i * tw, 0))
        p = self.dir / "renders" / "sheet.png"; p.parent.mkdir(exist_ok=True); s.save(p)
        print(json.dumps({"event": "sheet", "file": str(p)}))


def _render_part(job):
    ep_dir, out, f0, f1, ev, threads = job
    ep = Episode(ep_dir)
    part = int(Path(out).stem[1:])
    try:
        ep.render(out, f0, f1, ev, quiet=True, threads=threads)
    except Exception as err:   # report which scene broke and where, instead of a bare crash
        import traceback
        t = getattr(ep, "_last_t", f0 / FPS)
        scene = next((l["key"] for l in reversed(ep.lines) if t >= l["start"] - 0.15), ep.lines[0]["key"])
        tb = traceback.format_exc().strip().splitlines()
        return {"error": f"{type(err).__name__}: {err}", "t": round(t, 2), "scene": scene, "part": part,
                "trace": "\n".join(x for x in tb if "scenes.py" in x or not x.startswith("  File"))[-1200:]}
    return out


if __name__ == "__main__":
    ep = Episode(sys.argv[1])
    if len(sys.argv) > 3 and sys.argv[2] == "--sheet":
        ep.sheet([float(x) for x in sys.argv[3].split(",")])
    elif len(sys.argv) > 3 and sys.argv[2] == "--workers":
        ep.render_parallel(max(1, int(sys.argv[3])))
    else:
        ep.render()
