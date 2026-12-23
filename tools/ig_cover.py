"""Instagram/TikTok cover from a Squiggle Sim thumbnail: 1080x1920, with the whole thumbnail inside the
centered 3:4 area (1080x1440) that the Instagram and TikTok profile grids show. Yellow doodle rays fill the rest.

tools/thumbnail.py makes renders/cover_social.jpg next to every Shorts thumbnail automatically.
    .venv\\Scripts\\python.exe tools/ig_cover.py              make covers for every episode that lacks one
    .venv\\Scripts\\python.exe tools/ig_cover.py episodes/<id>   (re)make one episode's cover"""
import json, math, sys
from PIL import Image, ImageDraw, ImageFilter

YEL, INK = (255, 214, 60), (20, 20, 20)

PAPER = (231, 225, 203)

def ig_cover(thumb_path, out_path, look=""):
    th = Image.open(thumb_path).convert("RGB")
    W, H = 1080, 1920
    S = 3                                       # draw rays big, then shrink: smooth lines
    bg = Image.new("RGB", (W * S, H * S), PAPER if look == "deranged" else YEL)
    d = ImageDraw.Draw(bg)
    cx, cy = W * S / 2, H * S / 2
    for i in range(0 if look == "deranged" else 40):   # the deranged look: plain old paper, no rays
        a = i / 40 * 2 * math.pi + 0.04
        r0, r1 = 520 * S, 1500 * S
        w = (11 if i % 2 else 16) * S
        d.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], fill=INK, width=w)
    bg = bg.resize((W, H), Image.LANCZOS)
    # the thumbnail, scaled to fit inside the 3:4 safe area with a margin, framed like the site's cards
    safe_h = 1440 - 70
    tw = int(th.width * safe_h / th.height); thh = safe_h
    th = th.resize((tw, thh), Image.LANCZOS)
    x, y = (W - tw) // 2, (H - thh) // 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((x + 14, y + 16, x + tw + 14, y + thh + 16), 34, fill=INK + (255,))
    sd.rounded_rectangle((x - 9, y - 9, x + tw + 9, y + thh + 9), 34, fill=INK + (255,))
    bg.paste(sh, (0, 0), sh)
    mask = Image.new("L", (tw, thh), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, tw - 1, thh - 1), 26, fill=255)
    bg.paste(th, (x, y), mask)
    if look == "deranged":
        try:
            sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
            from thumbnail import grain_vignette
            bg = grain_vignette(bg)
        except Exception:
            pass
    bg.save(out_path, quality=92)

def for_episode(ep):
    from pathlib import Path
    ep = Path(ep)
    th, out = ep / "renders" / "thumbnail.jpg", ep / "renders" / "cover_social.jpg"
    if th.exists():
        from PIL import Image as _I
        if _I.open(th).width < _I.open(th).height:     # Shorts only; long videos are landscape
            try:
                look = json.loads((ep / "script.json").read_text(encoding="utf-8")).get("look", "")
            except Exception:
                look = ""
            ig_cover(th, out, look)
            return out


if __name__ == "__main__":
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    targets = [Path(a) for a in sys.argv[1:]] or [p for p in sorted((root / "episodes").iterdir())
                                                   if p.is_dir() and not (p / "renders" / "cover_social.jpg").exists()]
    for ep in targets:
        out = for_episode(ep if ep.is_absolute() else root / ep)
        if out:
            print(json.dumps({"event": "cover", "file": str(out.relative_to(root))}), flush=True)
