"""Starts the backend and the web app together. Press Ctrl+C to stop both."""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND, FRONTEND = ROOT / "backend", ROOT / "frontend"
PYTHON = BACKEND / ".venv-local" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def main() -> None:
    npm = shutil.which("npm")
    if not PYTHON.exists() or not npm:
        sys.exit("Run `python scripts/setup_local.py` first (Node.js is also required).")
    procs = [
        subprocess.Popen(
            [str(PYTHON), "-m", "uvicorn", "app.main:app", "--port", "8000"],
            cwd=BACKEND,
        ),
        subprocess.Popen([npm, "run", "dev"], cwd=FRONTEND),
    ]
    print("\nWeb app: http://localhost:5173   API: http://localhost:8000\n", flush=True)
    try:
        while all(p.poll() is None for p in procs):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            p.terminate()


if __name__ == "__main__":
    main()
