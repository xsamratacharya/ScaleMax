"""Set up the private environment used by the checkout launchers."""

import argparse
import hashlib
from pathlib import Path
import os
import subprocess
import sys

from runtime_tools import install_deno, prepend_path, supported_javascript


ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"
STAMP = VENV / ".scalemax-requirements"


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def setup():
    if not (3, 10) <= sys.version_info[:2] <= (3, 13):
        raise RuntimeError("ScaleMax needs Python 3.10 to 3.13. Python 3.12 is recommended.")
    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    version_check = "import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 13)))"
    try:
        usable = python.is_file() and subprocess.run(
            [python, "-c", version_check], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        usable = False
    if not usable:
        print("Creating ScaleMax's private Python environment...", flush=True)
        run(sys.executable, "-m", "venv", VENV)
    prepend_path(python.parent)

    fingerprint = hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()
    if not STAMP.is_file() or STAMP.read_text(encoding="ascii").strip() != fingerprint:
        print("Installing ScaleMax's Python dependencies...", flush=True)
        pip = subprocess.run([python, "-m", "pip", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if pip.returncode:
            run(python, "-m", "ensurepip", "--upgrade")
        run(python, "-m", "pip", "install", "--disable-pip-version-check", "-r", REQUIREMENTS)
        run(python, "-m", "pip", "check")
        STAMP.write_text(fingerprint + "\n", encoding="ascii")

    run(python, "-c", "import compat; "
        "assert compat.ffmpeg_ready(), 'FFmpeg and FFprobe are required. Install both on PATH and run ScaleMax again.'; "
        "import fastapi, uvicorn, yt_dlp, numpy, cv2, faster_whisper, PIL")

    if not supported_javascript():
        try:
            install_deno(python.parent)
            if not supported_javascript():
                raise RuntimeError("Deno could not run")
        except (OSError, ValueError, RuntimeError, KeyError, EOFError) as error:
            print(f"YouTube setup: {error}. Install Deno 2.3+ or Node.js 22+ for full YouTube support.", file=sys.stderr)
    return python


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup-only", action="store_true", help="Install and verify dependencies, then exit.")
    args = parser.parse_args()
    try:
        python = setup()
        if args.setup_only:
            print("ScaleMax dependencies are ready.")
            return 0
        os.chdir(ROOT)
        os.execv(python, [str(python), str(ROOT / "app.py")])
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"ScaleMax setup failed. {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
