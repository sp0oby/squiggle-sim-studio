"""Automated quality checks for a finished episode. The Critic agent runs this, then LOOKS at the frames.

    .venv\\Scripts\\python.exe tools/qa_check.py episodes/<id>

Writes EP/qa/qa_report.json, EP/qa/sheet.png (12 frames across the video) and EP/qa/frame_<scene>.png
(one full-size frame from the middle of every scene). Result is PASS only if every hard check passes.

Hard checks: final video exists, right length (Short 18-40 s, one version for every platform; old YouTube cuts
20-50 s; weekly long video 8-13 min), every fact verified with a source, voice clearly louder than music and effects,
loudness near YouTube's -14 LUFS, what Whisper hears matches the script, a real picture from the very first frame
(Shorts), no blank scenes.
"""
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.video import ffmpeg_exe, STAGE_Y  # noqa: E402
from engine.doodle import STAGE_H  # noqa: E402

NUMS = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven",
        "8": "eight", "9": "nine", "10": "ten"}


NUMWORDS = {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
            "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
            "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million",
            "billion", "trillion", "percent"}


def norm_words(s):
    """Words for the voice-vs-script match. Numbers are dropped on both sides (digits and number words,
    plus "a"/"and" inside number phrases), so "a thousand and twenty four" and "1,024" compare equal."""
    s = s.lower().replace("’", "'")
    s = re.sub(r"(?<=\d)[, ](?=\d{3}\b)", "", s)    # 1,024 / 143 000 -> 1024 / 143000
    s = s.replace("%", " ")
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    words = [w for w in s.split() if not w.isdigit()]
    out = []
    for i, w in enumerate(words):
        if w in NUMWORDS:
            continue
        if w in ("a", "and"):
            nxt = words[i + 1] if i + 1 < len(words) else ""
            prv = words[i - 1] if i else ""
            if nxt in NUMWORDS and (w == "a" or prv in NUMWORDS or prv.isdigit()):
                continue
        out.append(w)
    return out


def frame_at(video, t, out, size=None):
    vf = ["-vf", f"scale={size[0]}:{size[1]}"] if size else []
    subprocess.run([ffmpeg_exe(), "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", *vf, str(out)], check=True)
    return Image.open(out).convert("RGB")


def main(ep):
    ep = Path(ep).resolve()
    qa = ep / "qa"; qa.mkdir(exist_ok=True)
    checks = []
    def check(name, ok, detail, hard=True):
        checks.append({"check": name, "ok": bool(ok), "hard": hard, "detail": detail})

    final = ep / "renders" / "final.mp4"
    check("final video exists", final.exists(), str(final.relative_to(ROOT)) if final.exists() else "missing renders/final.mp4")
    if not final.exists():
        return finish(ep, checks)
    sc = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    tl = json.loads((ep / "audio" / "timeline.json").read_text(encoding="utf-8"))
    total = tl["total"] + 1.2
    long_form = sc.get("format") == "long"
    if long_form:
        check("length", 480 <= total <= 780, f"{total / 60:.1f} min (need 8 to 13 min: 8+ allows mid-roll ads)")
    elif sc.get("cut_of"):
        check("length", 20 <= total <= 50, f"{total:.1f} s (YouTube cut: need 20 to 50 s, best 30 to 45)")
    else:
        check("length", 18 <= total <= 40, f"{total:.1f} s (need 18 to 40 s, best 20 to 35: one version for every platform)")

    facts = sc.get("facts", [])
    bad = [f["claim"] for f in facts if f.get("status") != "verified" or not str(f.get("source", "")).startswith("http")]
    check("facts verified with sources", facts and not bad, f"{len(facts)} facts; not verified: {bad}" if bad else f"{len(facts)} facts, all verified")

    lv = json.loads((ep / "audio" / "levels.json").read_text(encoding="utf-8"))
    gap = lv["voice_rms_db"] - lv["loudest_background_while_speaking_db"]
    check("voice on top while speaking", gap >= 7, f"background peaks {gap:.1f} dB under the voice (need 7+)")
    check("no effect louder than the voice", lv["loudest_background_db"] <= lv["voice_rms_db"] + 2,
          f"loudest effect {lv['loudest_background_db']} dB vs voice {lv['voice_rms_db']} dB")

    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(final), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    lufs = float(m[-1]) if m else None
    check("loudness", lufs is not None and -16.5 <= lufs <= -12.5, f"{lufs} LUFS (target -14)")

    # listen check: does Whisper hear the script? (catches garbled or skipped words)
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("base.en", device="cpu", compute_type="int8", download_root=str(ROOT / ".models" / "whisper"))
        from engine.audio import wav16k
        segs, _ = model.transcribe(wav16k(ep / "audio" / "voice.wav"), language="en")
        heard = norm_words(" ".join(s.text for s in segs))
        want = norm_words(" ".join(l["text"] for l in sc["lines"]))
        sm = difflib.SequenceMatcher(a=want, b=heard)
        diffs = [f"script '{' '.join(want[a0:a1])}' / heard '{' '.join(heard[b0:b1])}'"
                 for op, a0, a1, b0, b1 in sm.get_opcodes() if op != "equal"]
        check("voice says the script", sm.ratio() >= 0.9, f"match {sm.ratio():.0%}; differences: {diffs[:12]}")
    except ImportError:
        check("voice says the script", True, "skipped: faster-whisper not installed", hard=False)

    # frames: a contact sheet + one full frame per scene for the Critic to look at
    times = [total * (i + 0.5) / 12 for i in range(12)]
    tw, th = (480, 270) if long_form else (270, 480)
    thumbs = [frame_at(final, t, qa / f"_t{i}.png", (tw, th)) for i, t in enumerate(times)]
    cols = 4 if long_form else 6
    sheet = Image.new("RGB", (tw * cols, th * (12 // cols)), "white")
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sheet.save(qa / "sheet.png")
    for p in qa.glob("_t*.png"):
        p.unlink()
    from engine.video import stage_box
    box = stage_box(sc)
    if not long_form:   # the swipe test happens in the first second: there must be a real picture at once
        im = frame_at(final, 0.2, qa / "frame_000_first.png")
        ink = float((np.asarray(im.crop(box).convert("L")) < 200).mean() * 100)
        check("picture from the first frame", ink >= 4.0,
              f"{ink:.1f}% of the stage is drawn at 0.2 s (need 4%+: open on the most dramatic moment, not an empty card)")
    blank = []
    lines_for_frames = tl["lines"] if not long_form else tl["lines"][:: max(1, len(tl["lines"]) // 24)]
    for i, ln in enumerate(tl["lines"]):
        if ln not in lines_for_frames:
            continue
        end = tl["lines"][i + 1]["start"] if i + 1 < len(tl["lines"]) else total
        t = (ln["start"] + end) / 2
        im = frame_at(final, t, qa / f"frame_{ln['key']}.png")
        stage = im.crop(box).convert("L")
        if ImageStat.Stat(stage).stddev[0] < 6:
            blank.append(ln["key"])
    check("no blank scenes", not blank, f"blank stage in: {blank}" if blank else "every scene has a picture")
    return finish(ep, checks)


def finish(ep, checks):
    hard_fail = [c for c in checks if c["hard"] and not c["ok"]]
    report = {"result": "FIX" if hard_fail else "PASS", "checks": checks,
              "look_at": ["qa/sheet.png"] + sorted(p.relative_to(ep).as_posix() for p in (ep / "qa").glob("frame_*.png"))}
    (ep / "qa").mkdir(exist_ok=True)
    (ep / "qa" / "qa_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({"event": "qa", "result": report["result"],
                      "failed": [c["check"] + ": " + c["detail"] for c in hard_fail]}), flush=True)
    return report


if __name__ == "__main__":
    main(sys.argv[1])
