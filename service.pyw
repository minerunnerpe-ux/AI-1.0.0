"""Invisible entry point: runs the assistant with no console window (pythonw)."""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DATA_DIR  # noqa: E402
from logger import setup_logging  # noqa: E402

OLLAMA_URL = "http://127.0.0.1:11434/api/tags"
CREATE_NO_WINDOW = 0x08000000
STARTUP_WAIT_SECONDS = 20


def ollama_running() -> bool:
    try:
        with urllib.request.urlopen(OLLAMA_URL, timeout=2):
            return True
    except (urllib.error.URLError, OSError):
        return False


def start_ollama_hidden() -> None:
    """Launch 'ollama serve' with no window flash (Windows CREATE_NO_WINDOW)."""
    kwargs: dict[str, object] = {}
    if os.name == "nt":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    subprocess.Popen(
        ["ollama", "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        **kwargs,
    )


def ensure_ollama() -> bool:
    if ollama_running():
        return True
    start_ollama_hidden()
    deadline = time.monotonic() + STARTUP_WAIT_SECONDS
    while time.monotonic() < deadline:
        if ollama_running():
            return True
        time.sleep(1.0)
    return False


def run() -> int:
    setup_logging(DATA_DIR, service_mode=True)
    import main

    ensure_ollama()
    main.main()
    return 0


if __name__ == "__main__":
    sys.exit(run())
