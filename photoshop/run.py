#!/usr/bin/env python3
"""Run a Photoshop retouch script on one photo, using settings from a job file.

    python3 photoshop/run.py photoshop/jobs/<shoot>/<photo>.json \
        --input photo.tif --jpg out.jpg [--psd out.psd]

--input is a 16-bit TIFF exported from Lightroom. The original is never written
to. Leave --psd out unless the layers are needed: a 45 MP layered PSD is large.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

APP = "Adobe Photoshop 2026"
HERE = Path(__file__).resolve().parent
MIN_FREE_GB = 4  # Photoshop's scratch files fail below about this


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job", type=Path)
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--jpg", type=Path, required=True)
    ap.add_argument("--psd", type=Path)
    ap.add_argument("--script", type=Path, default=HERE / "backdrop_retouch.jsx")
    args = ap.parse_args()

    job = json.loads(args.job.read_text())
    job["input"] = str(args.input.resolve(strict=True))
    for key in ("jpg", "psd"):
        out = getattr(args, key)
        if out:
            if out.resolve() == args.input.resolve():
                sys.exit("output would overwrite the input")
            out.parent.mkdir(parents=True, exist_ok=True)
            job[key] = str(out.resolve())
    free = shutil.disk_usage(args.jpg.resolve().parent).free / 1e9
    if free < MIN_FREE_GB:
        sys.exit(f"only {free:.1f} GB free; Photoshop needs about {MIN_FREE_GB} GB of scratch space")

    with tempfile.NamedTemporaryFile("w", suffix=".jsx", encoding="utf-8") as tmp:
        tmp.write(f"var JOB = {json.dumps(job)};\n" + args.script.read_text(encoding="utf-8"))
        tmp.flush()
        res = subprocess.run(
            ["osascript", "-e", "on run argv", "-e", "with timeout of 300 seconds",
             "-e", f'tell application "{APP}" to do javascript (read POSIX file (item 1 of argv) as «class utf8»)',
             "-e", "end timeout", "-e", "end run", tmp.name],
            capture_output=True, text=True)
    out = (res.stdout + res.stderr).strip()
    print(out)
    sys.exit(0 if out.startswith("ok") else 1)


if __name__ == "__main__":
    main()
