"""Make the episode's thumbnail in the channel's look (yellow burst, huge marker headline, the most dramatic moment,
Kevin panicking in the corner).

    .venv\\Scripts\\python.exe tools/thumbnail.py episodes/<id>      -> renders/thumbnail.jpg + qa/thumbnail_small.png

What goes in it comes from package.json "thumbnail":
    {"headline": "72 MILLION KID MILLIONAIRES?", "stamp": "WE DID THE MATH", "frame": 23.5}
- headline: 2 to 5 words, the curiosity hook. Shown huge, so short wins.
- stamp: optional red circled words at the bottom (3 words max).
- frame: optional second of the video to use as the picture. Ignored if scenes.py has a thumbnail(c) function,
  which draws a special still for the thumbnail (best: one huge, simple, dramatic image, no text).
qa/thumbnail_small.png shows it at phone size: if the headline isn't readable there, it's too long.
Weekly long videos (script.json "format": "long") get a 1280 x 720 landscape version of the same look.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import doodle as D  # noqa: E402
from engine.doodle import (INK, RED, WHITE, YEL, BRUSH, HAND, F, wline, wblob, speedlines, blob_pts, text,  # noqa: E402
                           STAGE_W, STAGE_H)
from engine.video import ffmpeg_exe, STAGE_Y, Episode  # noqa: E402

W, H = 1080, 1920


def kevin_head(d, cx, cy, r, w):
    wblob(d, cx, cy, r, r * 0.93, fill=WHITE, w=w, key="th_kh", off=(0, 0))
    for i, (ex, ey) in enumerate(((cx - r * 0.34, cy - r * 0.17), (cx + r * 0.32, cy - r * 0.22))):
        wblob(d, ex, ey, r * 0.27, r * 0.27, fill=WHITE, w=w * 0.7, key=f"th_ke{i}", off=(0, 0))
        d.ellipse([ex - r * 0.06, ey - r * 0.06, ex + r * 0.06, ey + r * 0.06], fill=INK)
    wblob(d, cx, cy + r * 0.48, r * 0.17, r * 0.22, fill=INK, w=w * 0.6, key="th_km", off=(0, 0))


def split_lines(words, max_w, size, max_lines=3, min_size=60):
    """Fewest lines (up to max_lines), largest size, most even split."""
    for s in range(size, min_size - 1, -4):
        f = F(s, BRUSH)
        for n in range(1, max_lines + 1):
            best = None
            def go(start, left, acc):
                nonlocal best
                if left == 1:
                    rest = " ".join(words[start:])
                    if rest and f.getlength(rest) <= max_w:
                        cand = acc + [rest]
                        spread = max(len(x) for x in cand) - min(len(x) for x in cand)
                        if best is None or spread < best[1]:
                            best = (cand, spread)
                    return
                for k in range(start + 1, len(words)):
                    a = " ".join(words[start:k])
                    if f.getlength(a) <= max_w:
                        go(k, left - 1, acc + [a])
            if n <= len(words):
                go(0, n, [])
            if best:
                return best[0], s
    return [" ".join(words)], min_size


def split_headline(words, max_w, size):
    """Best 1 or 2 line split of the headline at the largest size that fits."""
    best = None
    for s in range(size, 70, -6):
        f = F(s, BRUSH)
        if f.getlength(" ".join(words)) <= max_w:
            return [" ".join(words)], s
        for k in range(1, len(words)):
            a, b = " ".join(words[:k]), " ".join(words[k:])
            if f.getlength(a) <= max_w and f.getlength(b) <= max_w:
                cand = ([a, b], s)
                if best is None or abs(len(a) - len(b)) < abs(len(best[0][0]) - len(best[0][1])):
                    best = cand
        if best:
            return best
    return [" ".join(words)], 70


def art_from_scene(ep, bg=WHITE):
    """Render scenes.py thumbnail(c) for a couple of seconds (so swarms etc. settle) and keep the last frame."""
    e = Episode(ep)
    import importlib.util
    spec = importlib.util.spec_from_file_location("thumb_" + ep.name.replace("-", "_"), ep / "scenes.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    fn = getattr(mod, "thumbnail", None)
    if not fn:
        return None
    img = None
    for i in range(75):
        D.BOIL = i // 3
        img = Image.new("RGB", (STAGE_W, STAGE_H), bg)
        e.ctx.setup("thumbnail", {"key": "thumbnail", "text": ""}, i / 30, 2.5, i / 30, img)
        fn(e.ctx)
    return img


def art_from_video(ep, t):
    out = ep / "renders" / "_thumbframe.png"
    subprocess.run([ffmpeg_exe(), "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(ep / "renders" / "final.mp4"),
                    "-frames:v", "1", str(out)], check=True)
    from engine.video import stage_box
    sc = json.loads((ep / "script.json").read_text(encoding="utf-8")) if (ep / "script.json").exists() else {}
    im = Image.open(out).convert("RGB").crop(stage_box(sc))
    out.unlink(missing_ok=True)
    return im


def stamp(d, s, cx, cy, size):
    f = F(size, BRUSH)
    tw = f.getlength(s)
    pts = blob_pts(cx, cy, tw / 2 + 50, size * 0.85, "th_st", n=30, j=0.06)
    d.polygon(pts, fill=WHITE)
    d.line(pts + [pts[0], pts[1]], fill=RED, width=10, joint="curve")
    d.text((cx, cy), s, font=f, fill=RED, anchor="mm")


def make_landscape(ep, spec, headline, art):
    LW, LH = 1280, 720
    im = Image.new("RGB", (LW, LH), YEL)
    d = ImageDraw.Draw(im)
    speedlines(d, 900, 380, 200, 1100, 56, "thl_sp", w=7)
    # the picture on the right, tilted
    ph = 600
    pic = art.resize((int(ph * art.width / art.height), ph), Image.LANCZOS)
    frame = Image.new("RGBA", (pic.width + 28, pic.height + 28), (255, 255, 255, 255))
    frame.paste(pic, (14, 14))
    g = ImageDraw.Draw(frame)
    g.rectangle([2, 2, frame.width - 3, frame.height - 3], outline=INK, width=7)
    frame = frame.rotate(2.5, expand=True, resample=Image.BICUBIC)
    im.paste(frame, (LW - frame.width - 18, int(LH / 2 - frame.height / 2)), frame)
    d = ImageDraw.Draw(im)
    # headline on the left, up to 3 lines
    lines, size = split_lines(headline.split(), 560, 150)
    y0 = 70
    d.rectangle([0, y0 - 20, min(600, LW - frame.width - 24), y0 + len(lines) * size + 25], fill=YEL)
    for i, ln in enumerate(lines):
        text(d, 300, y0 + size * 0.55 + i * size * 1.0, ln, size, INK, BRUSH)
    kevin_head(d, 120, LH - 120, 90, 11)
    text(d, 205, LH - 215, "?", 130, RED, BRUSH)
    if spec.get("stamp"):
        stamp(d, spec["stamp"].strip().upper(), 400, LH - 95, 56)
    out = ep / "renders" / "thumbnail.jpg"
    im.save(out, quality=88, optimize=True)
    im.resize((320, 180), Image.LANCZOS).save(ep / "qa" / "thumbnail_small.png")
    print(json.dumps({"event": "thumbnail", "file": str(out.relative_to(ROOT)), "kb": out.stat().st_size // 1024,
                      "headline": lines, "size": size, "format": "landscape"}), flush=True)


def stare_head(d, cx, cy, r, w):
    """Kevin's deranged stare: huge round eyes, pin-prick pupils, a tiny flat mouth."""
    wblob(d, cx, cy, r, r * 0.93, fill=WHITE, w=w, key="th_sh", off=(0, 0))
    for i, (ex, ey) in enumerate(((cx - r * 0.36, cy - r * 0.18), (cx + r * 0.33, cy - r * 0.22))):
        wblob(d, ex, ey, r * 0.33, r * 0.33, fill=WHITE, w=w * 0.7, key=f"th_se{i}", off=(0, 0))
        d.ellipse([ex - r * 0.05, ey - r * 0.05, ex + r * 0.05, ey + r * 0.05], fill=INK)
    wline(d, [(cx - r * 0.12, cy + r * 0.5), (cx + r * 0.12, cy + r * 0.51)], w=w * 0.6, key="th_smo")


def grain_vignette(im):
    import numpy as np
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    vig = (np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6 * 150).astype(np.uint8)
    g = np.random.default_rng(7)
    rgba = np.zeros((h, w, 4), np.uint8)
    n = g.integers(0, 2, (h, w), dtype=np.uint8) * 255
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = n
    rgba[..., 3] = (g.random((h, w)) < 0.07).astype(np.uint8) * 26
    dark = vig > 0
    rgba[dark, 0:3] = np.array([28, 24, 18], np.uint8)
    rgba[dark, 3] = np.maximum(rgba[dark, 3], vig[dark])
    return Image.alpha_composite(im.convert("RGBA"), Image.fromarray(rgba, "RGBA")).convert("RGB")


def make_deranged(ep, spec, headline, art):
    """The Dec 2026 look: old sickly paper, grain, vignette, black marker headline with the numbers in red,
    the most unsettling still in a plain ink frame, Kevin staring from the corner."""
    im = Image.new("RGB", (W, H), D.PAPER_DERANGED)
    d = ImageDraw.Draw(im)
    lines, size = split_headline(headline.split(), 960, 200)
    y = 150
    for i, ln in enumerate(lines):
        words = ln.split()
        f = F(size, BRUSH)
        tw = f.getlength(ln)
        x = W / 2 - tw / 2
        for wd in words:
            col = RED if any(ch.isdigit() for ch in wd) else INK
            d.text((x, y + i * size * 1.0), wd, font=f, fill=col, anchor="lm")
            x += f.getlength(wd + " ")
    top = int(y + len(lines) * size * 1.0 + 10)
    fw = 900
    pic = art.resize((fw, int(fw * art.height / art.width)), Image.LANCZOS)
    max_h = H - top - 330
    if pic.height > max_h:
        pic = pic.crop((0, (pic.height - max_h) // 2, pic.width, (pic.height - max_h) // 2 + max_h))
    px = int(W / 2 - pic.width / 2)
    im.paste(pic, (px, top))
    d = ImageDraw.Draw(im)
    wline(d, [(px - 6, top - 6), (px + pic.width + 6, top - 8), (px + pic.width + 8, top + pic.height + 6),
              (px - 8, top + pic.height + 8)], w=8, key="th_dfr", closed=True)
    stare_head(d, 190, H - 200, 120, 13)
    if spec.get("stamp"):
        text(d, 650, H - 200, spec["stamp"].strip().lower(), 92, RED, BRUSH)
    im = grain_vignette(im)
    out = ep / "renders" / "thumbnail.jpg"
    im.save(out, quality=88, optimize=True)
    im.resize((180, 320), Image.LANCZOS).save(ep / "qa" / "thumbnail_small.png")
    print(json.dumps({"event": "thumbnail", "look": "deranged", "file": str(out.relative_to(ROOT)), "kb": out.stat().st_size // 1024,
                      "headline": lines, "size": size}), flush=True)
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        import ig_cover
        ig_cover.for_episode(ep)
    except Exception as ex:
        print(json.dumps({"event": "cover_skip", "msg": str(ex)[:200]}), flush=True)


def make(ep):
    ep = Path(ep).resolve()
    pkg = json.loads((ep / "package.json").read_text(encoding="utf-8")) if (ep / "package.json").exists() else {}
    spec = pkg.get("thumbnail") or {}
    headline = (spec.get("headline") or pkg.get("title") or ep.name.split("-", 1)[-1].replace("-", " ")).strip().upper()
    D.BOIL = 0
    sc0 = json.loads((ep / "script.json").read_text(encoding="utf-8")) if (ep / "script.json").exists() else {}
    deranged = sc0.get("look") == "deranged"
    art = art_from_scene(ep, D.PAPER_DERANGED if deranged else WHITE)
    if art is None:
        tl = json.loads((ep / "audio" / "timeline.json").read_text(encoding="utf-8"))
        art = art_from_video(ep, float(spec.get("frame") or tl["total"] * 0.45))

    (ep / "renders").mkdir(exist_ok=True); (ep / "qa").mkdir(exist_ok=True)
    sc = json.loads((ep / "script.json").read_text(encoding="utf-8")) if (ep / "script.json").exists() else {}
    if sc.get("format") == "long":
        return make_landscape(ep, spec, headline, art)
    if deranged:
        return make_deranged(ep, spec, headline, art)
    im = Image.new("RGB", (W, H), YEL)
    d = ImageDraw.Draw(im)
    speedlines(d, W / 2, 1060, 380, 1700, 64, "th_sp", w=9)
    # headline on a clean yellow band so it reads at thumbnail size
    lines, size = split_headline(headline.split(), 1000, 210)
    band_h = 70 + len(lines) * size * 1.02
    d.rectangle([0, 60, W, 60 + band_h], fill=YEL)
    for i, ln in enumerate(lines):
        text(d, W / 2, 60 + 45 + size * 0.5 + i * size * 1.0, ln, size, INK, BRUSH)
    # the picture, in a tilted white frame
    fw = 930
    pic = art.resize((fw, int(fw * art.height / art.width)), Image.LANCZOS)
    frame = Image.new("RGBA", (pic.width + 36, pic.height + 36), (255, 255, 255, 255))
    frame.paste(pic, (18, 18))
    g = ImageDraw.Draw(frame)
    g.rectangle([2, 2, frame.width - 3, frame.height - 3], outline=INK, width=8)
    frame = frame.rotate(-2.5, expand=True, resample=Image.BICUBIC)
    top = int(60 + band_h + 30)
    im.paste(frame, (int(W / 2 - frame.width / 2), top), frame)
    d = ImageDraw.Draw(im)
    # Kevin, panicking in the corner, and the stamp
    kevin_head(d, 200, H - 260, 150, 16)
    text(d, 330, H - 420, "?", 200, RED, BRUSH)
    if spec.get("stamp"):
        stamp(d, spec["stamp"].strip().upper(), 680, H - 200, 96)
    (ep / "renders").mkdir(exist_ok=True); (ep / "qa").mkdir(exist_ok=True)
    out = ep / "renders" / "thumbnail.jpg"
    im.save(out, quality=88, optimize=True)
    (ep / "qa").mkdir(exist_ok=True)
    im.resize((180, 320), Image.LANCZOS).save(ep / "qa" / "thumbnail_small.png")
    print(json.dumps({"event": "thumbnail", "file": str(out.relative_to(ROOT)), "kb": out.stat().st_size // 1024,
                      "headline": lines, "size": size}), flush=True)
    try:   # Instagram/TikTok cover that survives their 3:4 profile-grid crop
        sys.path.insert(0, str(Path(__file__).parent))
        import ig_cover
        ig_cover.for_episode(ep)
    except Exception as ex:
        print(json.dumps({"event": "cover_skip", "msg": str(ex)[:200]}), flush=True)


if __name__ == "__main__":
    make(sys.argv[1])
