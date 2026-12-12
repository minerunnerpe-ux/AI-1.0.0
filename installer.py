"""Install pipeline: venv, dependencies, model, autostart, launcher shortcuts."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CREATE_NO_WINDOW = 0x08000000
LAUNCHER_NAME = "AI-1.0.0 Assistant"


def venv_python() -> Path:
    scripts = "Scripts" if os.name == "nt" else "bin"
    return ROOT / ".venv" / scripts / ("python.exe" if os.name == "nt" else "python")


def is_installed() -> bool:
    return venv_python().exists()


def run_step(cmd: list[str], cwd: Path, on_line: Callable[[str], None]) -> bool:
    kwargs: dict[str, object] = {}
    if os.name == "nt":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        process = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            **kwargs,
        )
    except OSError as error:
        on_line(f"could not start {cmd[0]}: {error}")
        return False
    assert process.stdout is not None
    for line in process.stdout:
        on_line(line.rstrip())
    return process.wait() == 0


def _venv_step(on_line: Callable[[str], None]) -> bool:
    if is_installed():
        on_line("virtualenv already present")
        return True
    on_line("creating the private Python environment...")
    return run_step([sys.executable, "-m", "venv", str(ROOT / ".venv")], ROOT, on_line)


def _deps_step(on_line: Callable[[str], None]) -> bool:
    python = str(venv_python())
    on_line("installing voice, hearing and tool packages (one-time download)...")
    if not run_step([python, "-m", "pip", "install", "--upgrade", "pip"], ROOT, on_line):
        return False
    for requirements in ("requirements.txt", "requirements-dev.txt"):
        on_line(f"installing {requirements}...")
        if not run_step([python, "-m", "pip", "install", "-r", ROOT / requirements], ROOT, on_line):
            return False
    return True


def _model_step(on_line: Callable[[str], None]) -> bool:
    sys.path.insert(0, str(ROOT))
    from config import get_config

    model = get_config().brain_model
    if not ollama_available():
        on_line("Ollama not found; skipping the model download for now")
        return True
    on_line(f"downloading the reasoning model '{model}' (the big one-time download)...")
    return run_step(["ollama", "pull", model], ROOT, on_line)


def _audit_step(on_line: Callable[[str], None]) -> bool:
    on_line("running the built-in health check on every subsystem...")
    return run_step([str(venv_python()), "audit.py"], ROOT, on_line)


INSTALL_STEPS: tuple[tuple[str, Callable[[Callable[[str], None]], bool]], ...] = (
    ("Preparing the private Python environment", _venv_step),
    ("Installing packages", _deps_step),
    ("Downloading the reasoning model", _model_step),
    ("Verifying every subsystem", _audit_step),
)


def ollama_available() -> bool:
    from shutil import which

    return which("ollama") is not None


def startup_entry_path() -> Path | None:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    return (
        Path(appdata)
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
        / "offline_assistant_service.vbs"
    )


def autostart_enabled() -> bool:
    entry = startup_entry_path()
    return bool(entry and entry.exists())


def set_autostart(enable: bool) -> str | None:
    entry = startup_entry_path()
    if entry is None:
        return "APPDATA is not set; autostart is Windows-only"
    if not enable:
        if entry.exists():
            entry.unlink()
        return None
    entry.parent.mkdir(parents=True, exist_ok=True)
    pythonw = venv_python().with_name("pythonw.exe")
    service = ROOT / "service.pyw"
    entry.write_text(
        'Set shell = CreateObject("WScript.Shell")\n'
        f'shell.CurrentDirectory = "{ROOT}"\n'
        f'shell.Run """{pythonw}"" ""{service}""", 0, False\n',
        encoding="utf-8",
    )
    return None


def _shell_folder(name: str) -> Path | None:
    try:
        import ctypes.wintypes

        buffer = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH)
        result = ctypes.windll.shell32.SHGetFolderPathW(None, name, None, 0, buffer)
    except (ImportError, AttributeError):
        return None
    return Path(buffer.value) if result == 0 else None


def launcher_paths() -> list[Path]:
    targets: list[Path | None] = []
    desktop = _shell_folder(0)
    programs = _shell_folder(0x0002)
    if desktop:
        targets.append(desktop / f"{LAUNCHER_NAME}.lnk")
    if programs:
        targets.append(programs / LAUNCHER_NAME / f"{LAUNCHER_NAME}.lnk")
    return [path for path in targets if path is not None]


def create_launcher_shortcuts() -> tuple[str | None, list[Path]]:
    created: list[Path] = []
    pythonw = venv_python().with_name("pythonw.exe")
    hud = ROOT / "main.py"
    for target in launcher_paths():
        launcher = target.with_suffix(".vbs")
        launcher.parent.mkdir(parents=True, exist_ok=True)
        launcher.write_text(
            'Set shell = CreateObject("WScript.Shell")\n'
            f'shell.CurrentDirectory = "{ROOT}"\n'
            f'shell.Run """{pythonw}"" ""{hud}""", 1, False\n',
            encoding="utf-8",
        )
        created.append(launcher)
    if not created:
        return "no Start Menu or Desktop folder found", []
    return None, created


def launch_assistant(with_hud: bool = True) -> bool:
    python = venv_python()
    if os.name == "nt":
        python = python.with_name("pythonw.exe")
    program = ROOT / ("main.py" if with_hud else "service.pyw")
    kwargs: dict[str, object] = {}
    if os.name == "nt":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        subprocess.Popen([str(python), str(program)], cwd=str(ROOT), **kwargs)
    except OSError:
        return False
    return True
