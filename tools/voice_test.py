"""Audition narrator voices (no AI credits; runs on this PC).

    .venv\\Scripts\\python.exe tools/voice_test.py            -> brand/voice/tests/*.wav  (listen, pick a number)
    .venv\\Scripts\\python.exe tools/voice_test.py --pick 3   -> that voice becomes the narrator (brand/voice/ref.wav)
    .venv\\Scripts\\python.exe tools/voice_test.py --kokoro   -> switch back to the old Kokoro voice

Every test file reads the same lines, so you only compare the voice and the rhythm. 00 is the current Kokoro
voice (am_michael), for comparison. Then the picked voice is cloned for every line of every future episode.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "brand" / "voice" / "tests"
SETTINGS = ROOT / "brand" / "settings.json"

TEST = ("Kevin just dunked for the first time in his life. What if he jumped on Mars? "
        "Mars has about a third of Earth's gravity, so the same jump goes almost three times higher. "
        "Kevin clears the hoop, the backboard, and the roof of the gym. "
        "He's still going up. Somebody please tell him how to land.")

# (instruct, seed): an energetic narrator is the goal; several seeds per description because each seed is a new voice
CANDIDATES = [
    ("male, young adult, moderate pitch, american accent", 11),
    ("male, young adult, moderate pitch, american accent", 23),
    ("male, young adult, low pitch, american accent", 5),
    ("male, young adult, low pitch, american accent", 42),
    ("male, middle-aged, low pitch, american accent", 8),
    ("male, middle-aged, moderate pitch, american accent", 17),
    ("male, young adult, moderate pitch, british accent", 3),
    ("female, young adult, moderate pitch, american accent", 9),
]


def settings():
    return json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}


def save_settings(st):
    SETTINGS.write_text(json.dumps(st, indent=2), encoding="utf-8")


def make_tests(speed):
    OUT.mkdir(parents=True, exist_ok=True)
    try:   # 00: the current voice, for comparison
        from engine.audio import _kokoro
        a, sr = _kokoro().create(TEST, voice="am_michael", speed=1.12, lang="en-us")
        sf.write(OUT / "00_kokoro_michael_current.wav", a, sr)
    except Exception as err:
        print(json.dumps({"event": "warning", "msg": f"kokoro sample failed: {err}"}), flush=True)
    from engine.tts_omnivoice import design, device
    print(json.dumps({"event": "start", "device": device(), "voices": len(CANDIDATES)}), flush=True)
    index = []
    for i, (instruct, seed) in enumerate(CANDIDATES, 1):
        a, sr = design(TEST, instruct, seed, speed=speed)
        name = f"{i:02d}_" + instruct.replace(", ", "_").replace(" ", "-") + f"_s{seed}.wav"
        sf.write(OUT / name, np.asarray(a, np.float32).reshape(-1), sr)
        index.append({"n": i, "file": name, "instruct": instruct, "seed": seed})
        print(json.dumps({"event": "voice", "n": i, "file": name}), flush=True)
    (OUT / "index.json").write_text(json.dumps({"text": TEST, "speed": speed, "voices": index}, indent=1), encoding="utf-8")
    print(json.dumps({"event": "done", "folder": str(OUT),
                      "next": "listen, then: tools/voice_test.py --pick <number>"}), flush=True)


def pick(n):
    """n = 0 clones the current Kokoro voice (Michael's sound, OmniVoice's phrasing); 1+ = a designed voice."""
    idx = json.loads((OUT / "index.json").read_text(encoding="utf-8"))
    if n == 0:
        v = {"file": "00_kokoro_michael_current.wav", "instruct": "clone of Kokoro am_michael", "seed": None}
    else:
        v = next(x for x in idx["voices"] if x["n"] == n)
    vd = ROOT / "brand" / "voice"
    shutil.copy(OUT / v["file"], vd / "ref.wav")
    (vd / "ref.txt").write_text(idx["text"], encoding="utf-8")
    st = settings()
    st["voice"] = {"engine": "omnivoice", "picked": v["file"], "instruct": v["instruct"], "seed": v["seed"],
                   "speed": idx.get("speed")}
    save_settings(st)
    print(json.dumps({"event": "picked", **st["voice"]}), flush=True)
    preview(idx["text"])


def preview(text):
    """Read the test lines the way a real episode does (one line at a time, same gaps) with the picked narrator."""
    import re
    from engine.audio import LINE_GAP, SR
    from engine.tts_omnivoice import Narrator
    nar = Narrator()
    parts = []
    for line in [x for x in re.split(r"(?<=[.?!])\s+", text) if x.strip()]:
        parts += [nar.say(line, SR), np.zeros(int(LINE_GAP * SR), np.float32)]
    out = OUT / "PREVIEW_picked_voice_like_a_real_episode.wav"
    sf.write(out, np.concatenate(parts), SR)
    print(json.dumps({"event": "preview", "file": str(out)}), flush=True)


def back_to_kokoro():
    st = settings()
    st["voice"] = {**(st.get("voice") or {}), "engine": "kokoro"}
    save_settings(st)
    print(json.dumps({"event": "voice_engine", "engine": "kokoro"}), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pick", type=int)
    ap.add_argument("--kokoro", action="store_true")
    ap.add_argument("--speed", type=float, default=None, help="1.0 = natural; try 1.1 for a bit more energy")
    a = ap.parse_args()
    if a.kokoro:
        back_to_kokoro()
    elif a.pick is not None:
        pick(a.pick)
    else:
        make_tests(a.speed)
