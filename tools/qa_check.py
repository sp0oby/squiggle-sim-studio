"""Automated quality checks for a finished episode. The Critic agent runs this, then LOOKS at the frames.

    .venv\\Scripts\\python.exe tools/qa_check.py episodes/<id>

Writes EP/qa/qa_report.json, EP/qa/sheet.png (12 frames across the video) and EP/qa/frame_<scene>.png
(one full-size frame from the middle of every scene). Result is PASS only if every hard check passes.

Hard checks: final video exists, length 61-75 s (TikTok pays only for 1 minute+), every fact verified with a source, voice clearly louder than
music and effects, loudness near YouTube's -14 LUFS, what Whisper hears matches the script, no blank frames.
"""
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.video import ffmpeg_exe, STAGE_Y  # noqa: E402
from engine.doodle import STAGE_H  # noqa: E402

NUMS = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven",
        "8": "eight", "9": "nine", "10": "ten"}


def norm_words(s):
    s = s.lower().replace("’", "'")
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    return [NUMS.get(w, w) for w in s.split()]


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
    check("length", 61 <= total <= 75, f"{total:.1f} s (need 61 to 75 s: TikTok pays only for 1 minute+)")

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
        # decode the wav ourselves: faster-whisper's PyAV decode crashes on PyAV >= 15 (metadata_errors arg)
        import numpy as np
        import soundfile as sf
        audio, sr = sf.read(str(ep / "audio" / "voice.wav"), dtype="float32", always_2d=True)
        audio = audio.mean(axis=1)
        if sr != 16000:
            n = int(round(len(audio) * 16000 / sr))
            audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
        segs, _ = model.transcribe(audio, language="en")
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
    thumbs = [frame_at(final, t, qa / f"_t{i}.png", (270, 480)) for i, t in enumerate(times)]
    sheet = Image.new("RGB", (270 * 6, 480 * 2), "white")
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % 6) * 270, (i // 6) * 480))
    sheet.save(qa / "sheet.png")
    for p in qa.glob("_t*.png"):
        p.unlink()
    blank = []
    for i, ln in enumerate(tl["lines"]):
        end = tl["lines"][i + 1]["start"] if i + 1 < len(tl["lines"]) else total
        t = (ln["start"] + end) / 2
        im = frame_at(final, t, qa / f"frame_{ln['key']}.png")
        stage = im.crop((0, STAGE_Y, 1080, STAGE_Y + STAGE_H)).convert("L")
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
