"""Windows setup: virtualenv, dependencies, Ollama model, startup registration."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / ".venv"
VBS_NAME = "offline_assistant_service.vbs"


def fail(message: str) -> int:
    print(f"[setup] {message}")
    return 1


def venv_python() -> Path:
    scripts = "Scripts" if os.name == "nt" else "bin"
    return VENV_DIR / scripts / ("python.exe" if os.name == "nt" else "python")


def create_venv() -> int:
    if venv_python().exists():
        print("[setup] virtualenv already present")
        return 0
    print("[setup] creating virtualenv...")
    return subprocess.call([sys.executable, "-m", "venv", str(VENV_DIR)])


def install_dependencies() -> int:
    python = str(venv_python())
    print("[setup] installing dependencies (first run downloads packages)...")
    if subprocess.call([python, "-m", "pip", "install", "--upgrade", "pip"]) != 0:
        return 1
    for requirements in ("requirements.txt", "requirements-dev.txt"):
        if subprocess.call([python, "-m", "pip", "install", "-r", ROOT / requirements]) != 0:
            return 1
    return 0


def ensure_ollama_model(skip: bool) -> int:
    if skip:
        return 0
    sys.path.insert(0, str(ROOT))
    from config import get_config

    model = get_config().brain_model
    print(f"[setup] pulling the reasoning model '{model}' (one-time download)...")
    return subprocess.call(["ollama", "pull", model])


def startup_vbs_path() -> Path | None:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / VBS_NAME


def vbs_contents() -> str:
    pythonw = venv_python().with_name("pythonw.exe")
    service = ROOT / "service.pyw"
    return (
        'Set shell = CreateObject("WScript.Shell")\n'
        f'shell.CurrentDirectory = "{ROOT}"\n'
        f'shell.Run """{pythonw}"" ""{service}""", 0, False\n'
    )


def register_service() -> int:
    target = startup_vbs_path()
    if target is None:
        return fail("APPDATA is not set; startup registration is Windows-only")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(vbs_contents(), encoding="utf-8")
    print(f"[setup] registered silent autostart: {target}")
    return 0


def unregister_service() -> int:
    target = startup_vbs_path()
    if target is None:
        return fail("APPDATA is not set; startup registration is Windows-only")
    if target.exists():
        target.unlink()
        print(f"[setup] removed autostart entry: {target}")
    else:
        print("[setup] no autostart entry found")
    return 0


def service_status() -> int:
    target = startup_vbs_path()
    registered = bool(target and target.exists())
    print(f"[setup] silent autostart registered: {registered}")
    print(f"[setup] virtualenv ready: {venv_python().exists()}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Set up the offline assistant on Windows")
    parser.add_argument("--register", action="store_true", help="also register silent autostart")
    parser.add_argument("--unregister", action="store_true", help="remove the autostart entry")
    parser.add_argument("--status", action="store_true", help="show setup status only")
    parser.add_argument("--skip-model", action="store_true", help="do not run 'ollama pull'")
    args = parser.parse_args()
    if args.unregister:
        return unregister_service()
    if args.status:
        return service_status()
    for step in (create_venv, install_dependencies):
        code = step()
        if code != 0:
            return fail("a setup step failed; read the output above")
    code = ensure_ollama_model(args.skip_model)
    if code != 0:
        print("[setup] model pull failed; the assistant will tell you the exact command later")
    if args.register:
        register_service()
    print("[setup] done. Start now with: .venv\\Scripts\\python main.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
