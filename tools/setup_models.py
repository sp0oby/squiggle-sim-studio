"""One-time download of the free offline voice model (Kokoro, Apache-2.0) into .models/ (about 350 MB).

    .venv\\Scripts\\python.exe tools/setup_models.py
"""
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / ".models"
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.onnx": 300_000_000, "voices-v1.0.bin": 20_000_000}


def main():
    MODELS.mkdir(exist_ok=True)
    for name, min_size in FILES.items():
        p = MODELS / name
        if p.exists() and p.stat().st_size > min_size:
            print(f"ok      {name}")
            continue
        print(f"getting {name} ...", flush=True)
        tmp = p.with_suffix(".part")
        urllib.request.urlretrieve(BASE + name, tmp)
        tmp.replace(p)
        print(f"ok      {name} ({p.stat().st_size // 1_000_000} MB)")
    print("Voice model ready.")


if __name__ == "__main__":
    sys.exit(main())
