"""OmniVoice narrator (k2-fsa/OmniVoice, Apache-2.0): clearer voice, more natural phrasing than Kokoro.

Used by engine/audio.py when brand/settings.json has  "voice": {"engine": "omnivoice", ...}.
The narrator is a fixed reference clip (brand/voice/ref.wav + ref.txt) that every line clones, so the voice is the
same in every line and every episode. tools/voice_test.py makes candidate voices and saves the one you pick.

Install once:  install_voice.bat  (PyTorch + omnivoice; uses the NVIDIA GPU when there is one, else the CPU).
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
VOICE_DIR = ROOT / "brand" / "voice"
MODEL_ID = "k2-fsa/OmniVoice"
_M = {}


def device():
    import torch
    return "cuda:0" if torch.cuda.is_available() else "cpu"


def _ffmpeg_for_pydub():
    """pydub (used by omnivoice to read audio) can't find ffmpeg on Windows; point it at the bundled one."""
    try:
        import imageio_ffmpeg
        from pydub import AudioSegment
        AudioSegment.converter = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass


def model():
    if "m" not in _M:
        import os
        import torch
        from omnivoice import OmniVoice
        os.environ.setdefault("USE_HUB_KERNELS", "0")
        _ffmpeg_for_pydub()
        dev = device()
        kw = dict(device_map=dev, dtype=torch.float16 if dev.startswith("cuda") else torch.float32)
        try:   # Hub "kernels" speed-ups need Triton, which doesn't exist on Windows: never use them
            _M["m"] = OmniVoice.from_pretrained(MODEL_ID, use_kernels=False, **kw)
        except TypeError:
            _M["m"] = OmniVoice.from_pretrained(MODEL_ID, **kw)
    return _M["m"]


def resample(x, sr_in, sr_out):
    x = np.asarray(x, np.float32).reshape(-1)
    if sr_in == sr_out:
        return x
    n = int(round(len(x) * sr_out / sr_in))
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def settings_voice():
    try:
        return (json.loads((ROOT / "brand" / "settings.json").read_text(encoding="utf-8")).get("voice") or {})
    except Exception:
        return {}


def design(text, instruct, seed, speed=None):
    """Voice design mode: a brand-new voice from a description like 'male, young adult, low pitch, american accent'."""
    import torch
    torch.manual_seed(seed)
    m = model()
    a = m.generate(text=text, language="English", instruct=instruct, speed=speed)[0]
    return a, m.sampling_rate


class Narrator:
    """Clones brand/voice/ref.wav for every line."""

    def __init__(self, speed=None):
        ref, txt = VOICE_DIR / "ref.wav", VOICE_DIR / "ref.txt"
        if not ref.exists() or not txt.exists():
            raise SystemExit("No narrator voice picked yet: run  tools/voice_test.py  and then  --pick N.")
        self.m = model()
        self.prompt = self.m.create_voice_clone_prompt(ref_audio=str(ref), ref_text=txt.read_text(encoding="utf-8").strip())
        self.speed = speed if speed is not None else settings_voice().get("speed")

    def say(self, text, sr_out, seed=7):
        import torch
        torch.manual_seed(seed)
        a = self.m.generate(text=text, language="English", voice_clone_prompt=self.prompt, speed=self.speed)[0]
        a = resample(a, self.m.sampling_rate, sr_out)
        # trim the silence the model leaves at the edges, so LINE_GAP / "pause" stay in control of the pacing
        loud = np.where(np.abs(a) > 0.01)[0]
        if len(loud):
            a = a[max(0, loud[0] - int(0.03 * sr_out)): loud[-1] + int(0.08 * sr_out)]
        return a.astype(np.float32)
