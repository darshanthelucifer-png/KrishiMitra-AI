"""One-command setup on any computer (Windows, Linux, macOS), running the AI models locally.

    python scripts/setup_local.py            # full: about 2 GB of model downloads
    python scripts/setup_local.py --small    # voice and leaf check only, about 800 MB

Needs Python 3.10, 3.11 or 3.12 and Node.js 20+. To keep large files off a small system drive,
clone the repository onto the drive you want: everything is stored inside the project folder.
"""

import argparse
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND, FRONTEND = ROOT / "backend", ROOT / "frontend"
VENV = BACKEND / ".venv-local"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
TMP = ROOT / ".setup-tmp"


def run(cmd: list, cwd: Path = BACKEND) -> None:
    print(">", " ".join(str(c) for c in cmd), flush=True)
    env = {**os.environ, "PIP_CACHE_DIR": str(TMP / "pip"), "PYTHONUTF8": "1"}
    subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, check=True)


def write_backend_env() -> None:
    env_file = BACKEND / ".env"
    lines = (env_file if env_file.exists() else BACKEND / ".env.example").read_text("utf-8").splitlines()
    values = dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))
    wanted = {"INFERENCE_MODE": "local"}
    if len(values.get("JWT_SECRET", "")) < 32:
        wanted["JWT_SECRET"] = secrets.token_urlsafe(48)
    kept = [line for line in lines if line.split("=", 1)[0] not in wanted]
    env_file.write_text("\n".join(kept + [f"{k}={v}" for k, v in wanted.items()]) + "\n", "utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--small", action="store_true")
    small = parser.parse_args().small
    if not (3, 10) <= sys.version_info[:2] <= (3, 12):
        sys.exit("Use Python 3.10, 3.11 or 3.12 (the vector database has no build for newer versions yet).")

    TMP.mkdir(exist_ok=True)
    if not PYTHON.exists():
        run([sys.executable, "-m", "venv", VENV])
    run([PYTHON, "-m", "pip", "install", "--upgrade", "pip"])
    if sys.platform.startswith("linux"):  # the default Linux wheel pulls gigabytes of GPU libraries
        run(
            [
                PYTHON,
                "-m",
                "pip",
                "install",
                "torch",
                "--index-url",
                "https://download.pytorch.org/whl/cpu",
            ]
        )
    run([PYTHON, "-m", "pip", "install", "-r", "requirements-local.txt"])
    write_backend_env()
    run([PYTHON, "scripts/download_models.py"] + (["--small"] if small else []))
    if not small:
        run([PYTHON, "scripts/ingest_books.py"])

    npm = shutil.which("npm")
    if npm:
        if not (FRONTEND / ".env").exists():
            shutil.copy(FRONTEND / ".env.example", FRONTEND / ".env")
        run([npm, "install"], cwd=FRONTEND)
    else:
        print("Node.js not found: install Node 20+ and run `npm install` in frontend/.")
    shutil.rmtree(TMP, ignore_errors=True)
    print("\nSetup finished. Start the app with:  python scripts/run_local.py")


if __name__ == "__main__":
    main()
