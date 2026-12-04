"""Voice, music, sound effects and the final mix. Free and offline (Kokoro TTS + synthesized audio).

    python -m engine.audio voice episodes/<id>   -> audio/voice.wav + audio/timeline.json (line + word timings)
    python -m engine.audio mix episodes/<id>     -> audio/mix.wav + renders/final.mp4 (needs renders/silent.mp4)

script.json lines: {"key": "hook", "text": "what the captions show", "say": "optional respelling for the voice"}
Use "say" when the voice mispronounces a word (e.g. "live" in "live here" -> "liv here").
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / ".models"
SR = 24000
rng = np.random.default_rng(5)


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


# ================================================================== VOICE
def _kokoro():
    from kokoro_onnx import Kokoro
    m, v = MODELS / "kokoro-v1.0.onnx", MODELS / "voices-v1.0.bin"
    if not m.exists() or not v.exists():
        raise SystemExit("Voice model missing: run  python tools/setup_models.py  once.")
    return Kokoro(str(m), str(v))

def _words_proportional(text, key, s, e):
    ws = text.split(); wts = [len(w) + 2 for w in ws]; tot = sum(wts); t = s; out = []
    for w, wt in zip(ws, wts):
        dd = (e - s) * wt / tot
        out.append({"w": w, "s": round(t, 3), "e": round(t + dd, 3), "key": key}); t += dd
    return out

def wav16k(path):
    """Read a wav as 16 kHz mono float32 for faster-whisper, without PyAV (PyAV/faster-whisper version clashes)."""
    import numpy as np
    import soundfile as sf
    a, sr = sf.read(str(path), dtype="float32", always_2d=True)
    a = a.mean(axis=1)
    if sr != 16000:
        n = int(len(a) * 16000 / sr)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype("float32")
    return a


def _words_aligned(lines, wav_path):
    """Use local Whisper word timestamps to place each caption word where it is actually spoken."""
    try:
        from faster_whisper import WhisperModel
    except Exception:
        return None
    try:
        model = WhisperModel("base.en", device="cpu", compute_type="int8", download_root=str(MODELS / "whisper"))
        segs, _ = model.transcribe(wav16k(wav_path), word_timestamps=True, language="en")
        heard = [(w.start, w.end, w.word.strip()) for s in segs for w in (s.words or [])]
    except Exception:
        return None
    out = []
    for ln in lines:
        hw = [h for h in heard if h[0] >= ln["start"] - 0.15 and h[1] <= ln["end"] + 0.25]
        ws = ln["text"].split()
        if len(hw) < 2:
            out += _words_proportional(ln["text"], ln["key"], ln["start"], ln["end"]); continue
        # map by character position: robust when the voice text ("say") differs from the captions
        hl = [len(h[2]) + 1 for h in hw]; hc = np.cumsum([0] + hl) / sum(hl)
        ht = [hw[0][0]] + [h[1] for h in hw]
        def time_at(f):
            return float(np.interp(f, hc, ht))
        dl = [len(w) + 1 for w in ws]; dc = np.cumsum([0] + dl) / sum(dl)
        for i, w in enumerate(ws):
            out.append({"w": w, "s": round(time_at(dc[i]), 3), "e": round(time_at(dc[i + 1]), 3), "key": ln["key"]})
    return out

LINE_GAP = 0.28        # silence between lines (on top of the line's own short tail); a line can ask for more with "pause"
SENTENCE_PAUSE = 0.38  # after . ! ? (what the voice naturally did before)
CLAUSE_PAUSE = 0.24    # after , ; : and dashes
_PIECES = re.compile(r"(?<=[.!?…])\s+|(?<=[,;:])\s+|\s+(?=[—–]\s)|(?<=[—–])\s+")


def _loud(a, sr=SR, floor=0.012):
    win = int(0.01 * sr)
    n = len(a) // win
    return np.abs(a[: n * win]).reshape(n, win).max(axis=1) > floor, win


def close_hesitations(a, sr=SR, max_gap=0.06):
    """Kokoro sometimes stops in the middle of a clause ("driver ants ... can hold"). A piece of text with no
    punctuation inside should flow, so any silence inside it longer than max_gap is closed up to max_gap.
    Lead/tail silence is trimmed too (the joins add the right pause back)."""
    loud, win = _loud(a, sr)
    idx = np.where(loud)[0]
    if not len(idx):
        return a
    keep, i, b, mg = [], max(0, idx[0] - 2), min(len(loud), idx[-1] + 6), max(1, int(max_gap / 0.01))
    while i < b:
        if loud[i]:
            keep.append(i); i += 1; continue
        j = i
        while j < b and not loud[j]:
            j += 1
        keep += list(range(i, j)) if j - i <= mg else list(range(i, i + mg // 2)) + list(range(j - (mg - mg // 2), j))
        i = j
    n = len(loud)
    out = a[: n * win].reshape(n, win)[keep].reshape(-1).astype(np.float32)
    f = min(len(out) // 4, int(0.004 * sr))
    if f:
        out[:f] *= np.linspace(0, 1, f); out[-f:] *= np.linspace(1, 0, f)
    return out


def speak(k, text, voice, speed):
    """One line: each sentence/clause spoken as a piece with its stray mid-clause stops closed, joined with the
    natural pause its punctuation calls for."""
    pieces = [p for p in _PIECES.split(text.strip()) if p and p.strip()]
    out = []
    for n, p in enumerate(pieces):
        s, sr = k.create(p.strip(), voice=voice, speed=speed, lang="en-us")
        assert sr == SR
        out.append(close_hesitations(s.astype(np.float32)))
        if n < len(pieces) - 1:
            end = p.rstrip()[-1:]
            out.append(np.zeros(int((SENTENCE_PAUSE if end in ".!?…" else CLAUSE_PAUSE) * SR), np.float32))
    out.append(np.zeros(int(0.12 * SR), np.float32))   # the short natural tail every line had
    return np.concatenate(out)


def make_voice(ep_dir):
    ep_dir = Path(ep_dir)
    sc = json.loads((ep_dir / "script.json").read_text(encoding="utf-8"))
    k = _kokoro()
    voice, speed = sc.get("voice", "am_michael"), float(sc.get("speed", 1.12))
    parts, lines, t = [], [], 0.0
    for ln in sc["lines"]:
        s = speak(k, ln.get("say") or ln["text"], voice, speed); dur = len(s) / SR
        gap = np.zeros(int(float(ln.get("pause", LINE_GAP)) * SR), np.float32)
        lines.append({"key": ln["key"], "text": ln["text"], "start": round(t, 3), "end": round(t + dur, 3)})
        parts += [s, gap]; t += dur + len(gap) / SR
    (ep_dir / "audio").mkdir(exist_ok=True)
    wav = ep_dir / "audio" / "voice.wav"
    sf.write(wav, np.concatenate(parts), SR)
    words = _words_aligned(lines, wav)
    method = "whisper" if words else "proportional"
    if not words:
        words = [w for ln in lines for w in _words_proportional(ln["text"], ln["key"], ln["start"], ln["end"])]
    tl = {"lines": lines, "words": words, "total": round(t, 3), "timing": method}
    (ep_dir / "audio" / "timeline.json").write_text(json.dumps(tl, indent=1), encoding="utf-8")
    print(json.dumps({"event": "voice", "seconds": round(t, 2), "timing": method}), flush=True)


# ================================================================== SYNTH HELPERS
def env(n, a=0.005, dec=0.2):
    t = np.arange(n) / SR
    return (np.minimum(1, t / a) * np.exp(-t / dec)).astype(np.float32)

def tone(f, n):
    """f: Hz, or an array of Hz per sample (glides)."""
    f = np.broadcast_to(np.asarray(f, np.float64), (n,))
    return np.sin(2 * np.pi * np.cumsum(f) / SR).astype(np.float32)

def noise_n(n):
    return rng.uniform(-1, 1, n).astype(np.float32)

def add(buf, x, t, g=1.0):
    i = int(t * SR)
    if i < 0 or i >= len(buf):
        return
    x = x[: len(buf) - i]
    buf[i:i + len(x)] += x * g

def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, "same").astype(np.float32)


# ================================================================== SOUND EFFECTS
def sfx_pop(**_):
    n = int(0.12 * SR); t = np.arange(n) / SR
    return tone(500 + 1400 * t / 0.12, n) * env(n, 0.002, 0.04)
def sfx_thud(**_):
    n = int(0.35 * SR); t = np.arange(n) / SR
    x = tone(120 * np.exp(-t / 0.08) + 50, n) * env(n, 0.001, 0.12)
    x[: int(0.01 * SR)] += noise_n(int(0.01 * SR)) * 0.5
    return x
def sfx_boom(**_):
    n = int(1.0 * SR); t = np.arange(n) / SR
    x = tone(90 * np.exp(-t / 0.2) + 35, n) * env(n, 0.002, 0.35) + lowpass(noise_n(n), 12) * env(n, 0.002, 0.25) * 1.5
    return x
def sfx_boing(**_):
    n = int(0.7 * SR); t = np.arange(n) / SR
    x = tone(180 + 120 * np.sin(2 * np.pi * 9 * t) * np.exp(-t / 0.3), n) * env(n, 0.005, 0.35)
    wn = int(0.3 * SR)
    w = np.zeros(wn + n, np.float32)
    w[:wn] += lowpass(noise_n(wn) * np.sin(np.linspace(0, np.pi, wn)).astype(np.float32), 8) * 0.3
    w[wn:] += x
    return w
def sfx_bonk(**_):
    n = int(0.25 * SR)
    return (tone(340, n) + 0.5 * tone(523, n)) * env(n, 0.001, 0.06)
def sfx_ding(**_):
    n = int(0.6 * SR)
    return (tone(1320, n) + 0.4 * tone(2640, n)) * env(n, 0.002, 0.25)
def sfx_whoosh(**_):
    n = int(0.45 * SR)
    return lowpass(noise_n(n), 6) * np.sin(np.linspace(0, np.pi, n)).astype(np.float32)
def sfx_splat(**_):
    n = int(0.3 * SR)
    return lowpass(noise_n(n), 20) * env(n, 0.002, 0.08) * 2 + tone(np.linspace(200, 60, n), n) * env(n, 0.002, 0.1)
def sfx_crash(**_):
    n = int(0.9 * SR)
    return noise_n(n) * env(n, 0.001, 0.3) * 0.8 + tone(np.linspace(300, 80, n), n) * env(n, 0.001, 0.2)
def sfx_ticks(dur=2.6, **_):
    out = np.zeros(int(dur * SR), np.float32); tt = 0.0
    while tt < dur - 0.1:
        add(out, noise_n(int(0.02 * SR)) * env(int(0.02 * SR), 0.001, 0.004), tt, 0.8); tt += 0.035 + 0.05 * (tt / dur) ** 2
    return out
def sfx_skitter(dur=4.0, **_):
    n = int(dur * SR); x = np.zeros(n, np.float32)
    for _ in range(int(dur * 90)):
        i = rng.integers(0, max(1, n - 400)); x[i:i + 200] += noise_n(200) * env(200, 0.0005, 0.002) * rng.uniform(0.3, 1)
    fade = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.4 * SR))
    return x * fade.astype(np.float32)
def sfx_whistle(**_):
    n = int(1.1 * SR); t = np.arange(n) / SR
    return tone(1500 * (1 - t / 1.2) + 250 + 18 * np.sin(2 * np.pi * 6 * t), n) * env(n, 0.03, 0.9)
def sfx_fanfare(**_):
    out = np.zeros(int(1.6 * SR), np.float32)
    for m, at, d in ((60, 0, 0.18), (64, 0.18, 0.18), (67, 0.36, 0.18), (72, 0.54, 0.9)):
        n = int(d * SR); f = 440 * 2 ** ((m - 69) / 12)
        add(out, sum(tone(f * h, n) / h for h in range(1, 7)) * env(n, 0.01, d), at)
    return out
def sfx_scribble(**_):
    n = int(0.4 * SR)
    return lowpass(noise_n(n), 3) * (0.5 + 0.5 * np.sin(np.arange(n) / SR * 2 * np.pi * 14)).astype(np.float32) * env(n, 0.01, 0.3)

SFX = {"pop": (sfx_pop, 0.55), "thud": (sfx_thud, 0.9), "boom": (sfx_boom, 0.8), "boing": (sfx_boing, 0.7),
       "bonk": (sfx_bonk, 0.6), "ding": (sfx_ding, 0.45), "whoosh": (sfx_whoosh, 0.5), "splat": (sfx_splat, 0.7),
       "crash": (sfx_crash, 0.6), "ticks": (sfx_ticks, 0.35), "skitter": (sfx_skitter, 0.35), "whistle": (sfx_whistle, 0.45),
       "fanfare": (sfx_fanfare, 0.5), "scribble": (sfx_scribble, 0.4)}


# ================================================================== MUSIC (kept quiet, under the voice)
def _taiko(big):
    n = int(0.6 * SR); t = np.arange(n) / SR
    x = tone((70 if big else 110) * np.exp(-t / 0.15) + (45 if big else 70), n) * env(n, 0.002, 0.22 if big else 0.12)
    x[: int(0.006 * SR)] += noise_n(int(0.006 * SR)) * 0.3
    return x

def _pad(freqs, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(sum(np.sin(2 * np.pi * f * h * t + h) / h ** 1.6 for h in range(1, 6)) for f in freqs).astype(np.float32)
    x = lowpass(x, int(0.004 * SR))
    return x * np.minimum(1, np.minimum(t / 0.6, (dur - t) / 0.6)).astype(np.float32) * 0.25

def music(mood, total):
    N = int(total * SR); buf = np.zeros(N + SR, np.float32)
    if mood == "none":
        return buf[:N]
    if mood == "tension":   # ticking clock + low pulse
        bpm = 100; beat = 60 / bpm; t = 0.0; b = 0
        roots = [[36.71, 55.0], [34.65, 51.91], [32.7, 49.0], [34.65, 51.91]]
        while t < total:
            add(buf, _pad(roots[b % 4], 4 * beat + 0.6), t - 0.3)
            for k in range(8):
                add(buf, noise_n(int(0.015 * SR)) * env(int(0.015 * SR), 0.001, 0.004), t + k * beat / 2, 0.35)
            add(buf, _taiko(False), t, 0.6)
            t += 4 * beat; b += 1
        return buf[:N]
    # "epic" (default): mock-heroic war drums over a low string drone
    bpm = 92; beat = 60 / bpm; bar = 4 * beat
    chords = [[36.71, 55.0, 73.42], [29.14, 43.65, 58.27], [24.5, 36.71, 49.0], [27.5, 41.2, 55.0]]
    big, small = _taiko(True), _taiko(False)
    t = 0.0; b = 0
    while t < total - 0.3:
        add(buf, _pad(chords[b % 4], bar + 0.6), t - 0.3)
        for off, bg in ((0, 1), (1.5, 1), (2, 0), (3, 1), (3.5, 0)):
            add(buf, big if bg else small, t + off * beat, 0.9 if bg else 0.5)
        if b % 4 == 3:
            for k in range(4):
                add(buf, small, t + (3 + k * 0.25) * beat, 0.4)
        t += bar; b += 1
    add(buf, _taiko(True) * 1.2, total - 0.5)
    return buf[:N]


# ================================================================== MIX
def _rms_db(x):
    return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9))

def mix(ep_dir):
    ep_dir = Path(ep_dir)
    sc = json.loads((ep_dir / "script.json").read_text(encoding="utf-8"))
    tl = json.loads((ep_dir / "audio" / "timeline.json").read_text(encoding="utf-8"))
    events = json.loads((ep_dir / "renders" / "events.json").read_text(encoding="utf-8"))
    total = tl["total"] + 1.2
    N = int(total * SR)
    voice, vsr = sf.read(ep_dir / "audio" / "voice.wav", dtype="float32")
    v = np.zeros(N, np.float32); v[: min(N, len(voice))] = voice[:N]
    # extra effects the director asked for in script.json: [{"sfx": "skitter", "line": "kevin", "at": 0.5, "dur": 6}]
    for x in sc.get("sfx", []):
        ln = next(l for l in tl["lines"] if l["key"] == x["line"])
        t0 = ln["start"] - 0.15 + x.get("at", 0)
        if x.get("cue"):
            hit = [w for w in tl["words"] if w["key"] == x["line"] and w["w"].lower().strip(",.?!").startswith(x["cue"].lower())]
            t0 = hit[0]["s"] if hit else t0
        events.append({"name": "extra", "t": t0, "sfx": x["sfx"], "dur": x.get("dur", 3)})
    fx = np.zeros(N + 3 * SR, np.float32)
    for e in events:
        if e.get("sfx") in SFX:
            fn, g = SFX[e["sfx"]]
            x = fn(dur=e.get("dur", 3))
            x = x / (np.abs(x).max() + 1e-9)
            add(fx, x, e["t"], g)
    fx = fx[:N]
    m = music(sc.get("music", "epic"), total)
    # ducking: everything under the voice dips while he talks
    k = int(0.2 * SR)
    e = lowpass(np.abs(v), k)
    speaking = lowpass((e > 0.01).astype(np.float32), k)
    vr = np.sqrt(np.mean(v[e > 0.01] ** 2))
    m = m / (np.sqrt(np.mean(m ** 2)) + 1e-9) * vr * 10 ** (-20 / 20) if m.any() else m
    fx = fx / (np.abs(fx).max() + 1e-9) * np.abs(v).max() * 0.30 if fx.any() else fx
    bg = m * (1 - 0.6 * speaking) + fx * (1 - 0.8 * speaking)
    out = v + bg
    out /= max(1.0, np.abs(out).max() / 0.95)
    sf.write(ep_dir / "audio" / "mix.wav", out, SR)
    # measurements for the QA check
    win = int(0.1 * SR)
    rb = np.sqrt(lowpass(bg ** 2, win))
    levels = {"voice_rms_db": round(_rms_db(v[e > 0.01]), 1),
              "loudest_background_db": round(float(20 * np.log10(rb.max() + 1e-9)), 1),
              "loudest_background_while_speaking_db": round(float(20 * np.log10((rb * (speaking > 0.5)).max() + 1e-9)), 1)}
    (ep_dir / "audio" / "levels.json").write_text(json.dumps(levels, indent=1), encoding="utf-8")
    # final: picture + mix, loudness-normalized for YouTube (two-pass)
    silent, final = ep_dir / "renders" / "silent.mp4", ep_dir / "renders" / "final.mp4"
    ff = ffmpeg_exe()
    r = subprocess.run([ff, "-hide_banner", "-i", str(ep_dir / "audio" / "mix.wav"), "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    t = r.stderr; j = json.loads(t[t.rindex("{"): t.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run([ff, "-y", "-v", "error", "-i", str(silent), "-i", str(ep_dir / "audio" / "mix.wav"), "-c:v", "copy",
                    "-af", ln, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final)], check=True)
    print(json.dumps({"event": "mixed", "file": str(final), **levels}), flush=True)


if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2]
    {"voice": make_voice, "mix": mix}[cmd](ep)
