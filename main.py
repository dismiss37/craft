#!/usr/bin/env python3
"""XNF CRAFTS - single entry point.

Run:  python main.py
Works on Pterodactyl panels (reads SERVER_PORT) and on a normal VPS.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEBAPP = ROOT / "webapp"
if not WEBAPP.exists():
    WEBAPP = ROOT / "XNF_CRAFTS" / "webapp"
sys.path.insert(0, str(WEBAPP))


def _ensure_deps() -> None:
    """Install requirements once if flask / requests / pycryptodome missing."""
    try:
        import flask  # noqa: F401
        import requests  # noqa: F401
        from Crypto.Cipher import AES  # noqa: F401
        return
    except ImportError:
        pass
    req = WEBAPP / "requirements.txt"
    print("Installing dependencies from", req, flush=True)
    # --user is right on shared panels, but breaks on read-only/container
    # filesystems - retry a plain install when it fails.
    for extra in (["--user"], []):
        try:
            code = subprocess.call(
                [sys.executable, "-m", "pip", "install", *extra, "-r", str(req)])
        except Exception as exc:  # pragma: no cover
            print("pip failed:", exc, flush=True)
            code = 1
        if code == 0:
            break
    try:
        import site
        paths = site.getusersitepackages()
        if isinstance(paths, str):
            paths = [paths]
        for p in paths or []:
            if p not in sys.path:
                sys.path.append(p)
    except Exception:
        pass


_ensure_deps()

from app import main as run_app  # noqa: E402

if __name__ == "__main__":
    run_app()
