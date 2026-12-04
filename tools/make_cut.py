"""Make the short YouTube cut of an episode from the full (TikTok) version. No AI, no new voice.

    .venv\\Scripts\\python.exe tools/make_cut.py episodes/<id>

The writer marks lines that only the full 61 s+ TikTok version needs with "tiktok_only": true in script.json.
This tool builds EP/yt/ with those lines removed: the voice is spliced from the full audio/voice.wav (same takes,
same timing inside each line), the scenes are reused, then the cut is rendered, mixed and QA-checked.
YouTube gets EP/yt/renders/final.mp4; TikTok keeps EP/renders/final.mp4.
If no line is marked, there is no cut and YouTube gets the full video.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.audio import LINE_GAP   # silence between lines, same as the full voice  # noqa: E402
YT_MIN, YT_MAX = 20, 50


def say(**kw):
    print(json.dumps(kw, ensure_ascii=False), flush=True)


def run(*args):
    p = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)
    last = {}
    for line in (p.stdout or "").splitlines():
        try:
            last = json.loads(line)
        except Exception:
            pass
    if p.returncode != 0:
        raise SystemExit(json.dumps({"event": "error", "step": args[1] if len(args) > 1 else args[0],
                                     "msg": (p.stderr or p.stdout or "")[-600:]}))
    return last


def build(ep):
    ep = Path(ep).resolve()
    sc = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    tl = json.loads((ep / "audio" / "timeline.json").read_text(encoding="utf-8"))
    drop = {l["key"] for l in sc["lines"] if l.get("tiktok_only")}
    out = ep / "yt"
    if not drop:
        if out.exists():
            shutil.rmtree(out, ignore_errors=True)
        say(event="cut", result="none", msg="No tiktok_only lines: YouTube uses the full video.")
        return
    if sc["lines"][0]["key"] in drop:
        raise SystemExit(json.dumps({"event": "error", "msg": "The hook (first line) can't be tiktok_only."}))
    keep = [l for l in sc["lines"] if l["key"] not in drop]

    # splice the voice: each kept line's audio + the usual gap, word timings shifted to match
    voice, sr = sf.read(ep / "audio" / "voice.wav", dtype="float32")
    parts, lines, words, t = [], [], [], 0.0
    by_key = {l["key"]: l for l in tl["lines"]}
    for l in keep:
        gap = np.zeros(int(float(l.get("pause", LINE_GAP)) * sr), np.float32)
        src = by_key[l["key"]]
        a, b = int(src["start"] * sr), int(src["end"] * sr)
        seg = voice[a:b]
        shift = t - src["start"]
        lines.append({**src, "start": round(t, 3), "end": round(t + len(seg) / sr, 3)})
        words += [{**w, "s": round(w["s"] + shift, 3), "e": round(w["e"] + shift, 3)} for w in tl["words"] if w["key"] == l["key"]]
        parts += [seg, gap]
        t += len(seg) / sr + len(gap) / sr
    total = round(t, 3)
    if not YT_MIN <= total + 1.2 <= YT_MAX:
        say(event="warning", msg=f"YouTube cut is {total + 1.2:.1f} s; aim for 30 to 45 s.")

    if out.exists():
        shutil.rmtree(out, ignore_errors=True)
    (out / "audio").mkdir(parents=True)
    sf.write(out / "audio" / "voice.wav", np.concatenate(parts), sr)
    (out / "audio" / "timeline.json").write_text(json.dumps({"lines": lines, "words": words, "total": total,
                                                             "timing": tl.get("timing", "")}, indent=1), encoding="utf-8")
    cut = dict(sc)
    cut["lines"] = keep
    cut["sfx"] = [x for x in sc.get("sfx", []) if x.get("line") not in drop]
    cut["cut_of"] = ep.name
    (out / "script.json").write_text(json.dumps(cut, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.copy(ep / "scenes.py", out / "scenes.py")

    rel = out.relative_to(ROOT).as_posix()
    try:
        run("-m", "engine.video", rel)
    except SystemExit as err:   # usually a scene cueing a word from a dropped line
        raise SystemExit(json.dumps({"event": "error", "msg": "The cut wouldn't render. A kept scene probably uses c.cue(..., key=) "
                                     "of a tiktok_only line, or reads state from one. " + str(err)[:400]}))
    run("-m", "engine.audio", "mix", rel)
    qa = run("tools/qa_check.py", rel)
    say(event="cut", result=qa.get("result"), seconds=round(total + 1.2, 1), dropped=sorted(drop),
        file=f"{rel}/renders/final.mp4", failed=qa.get("failed", []))


if __name__ == "__main__":
    build(sys.argv[1])
