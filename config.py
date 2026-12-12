"""Boot-time device profiling and the single source of every performance knob."""

from __future__ import annotations

import ctypes
import json
import os
import platform
import shutil
import sys
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
SKILLS_DIR = ROOT_DIR / "skills"
PROFILE_PATH = DATA_DIR / "device_profile.json"


class DeviceTier(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True)
class DeviceProfile:
    os_name: str
    cpu_cores: int
    cpu_speed_mhz: float
    total_ram_gb: float
    free_disk_gb: float
    has_gpu: bool
    tier: str


@dataclass(frozen=True)
class AssistantConfig:
    tier: str
    brain_model: str
    whisper_model: str
    whisper_compute_type: str
    whisper_threads: int
    whisper_lazy_load: bool
    beam_size: int
    history_turns: int
    max_reasoning_steps: int
    voice_quality: str
    tts_idle_unload_minutes: int
    max_listening_ram_mb: int
    pre_buffer_seconds: float = 0.3
    followup_window_seconds: int = 25
    directed_window_seconds: int = 90
    inner_life_interval_minutes: int = 45
    inner_life_quiet_minutes: int = 20
    min_speech_rms: float = 0.008
    min_zero_cross_rate: float = 0.02
    max_zero_cross_rate: float = 0.45
    silence_tail_seconds: float = 0.8
    max_utterance_seconds: float = 15.0
    tts_fade_ms: int = 15
    whisper_device: str = "auto"


def _total_ram_bytes() -> int:
    if sys.platform != "win32":
        try:
            return int(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"))
        except (ValueError, OSError, AttributeError):
            return 0
    c_ulong, c_ulonglong = ctypes.c_ulong, ctypes.c_ulonglong
    names = (
        "dwLength dwMemoryLoad ullTotalPhys ullAvailPhys ullTotalPageFile "
        "ullAvailPageFile ullTotalVirtual ullAvailVirtual ullAvailExtendedVirtual"
    ).split()
    types = (c_ulong, c_ulong) + (c_ulonglong,) * 7
    memory_status = type(
        "MemoryStatus", (ctypes.Structure,), {"_fields_": list(zip(names, types, strict=False))}
    )
    status = memory_status()
    status.dwLength = ctypes.sizeof(memory_status)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return int(status.ullTotalPhys)
    return 0


def _cpu_speed_mhz() -> float:
    try:
        text = Path("/proc/cpuinfo").read_text(encoding="utf-8")
    except OSError:
        return 0.0
    for line in text.splitlines():
        if line.lower().startswith("cpu mhz"):
            try:
                return float(line.split(":", 1)[1].strip())
            except ValueError:
                return 0.0
    return 0.0


def _detect_gpu() -> bool:
    try:
        import torch

        if torch.cuda.is_available():
            return True
    except ImportError:
        pass
    try:
        import onnxruntime

        return "CUDAExecutionProvider" in onnxruntime.get_available_providers()
    except ImportError:
        return False


def _select_tier(cores: int, ram_gb: float, has_gpu: bool) -> DeviceTier:
    if ram_gb > 8.0 or (has_gpu and ram_gb > 4.0):
        return DeviceTier.HIGH
    if ram_gb <= 4.0 or cores <= 2:
        return DeviceTier.LOW
    return DeviceTier.HIGH if has_gpu else DeviceTier.MEDIUM


def _profile_device() -> DeviceProfile:
    cores = os.cpu_count() or 1
    ram_gb = round(_total_ram_bytes() / 1024**3, 2)
    has_gpu = _detect_gpu()
    tier = _select_tier(cores, ram_gb, has_gpu)
    return DeviceProfile(
        os_name=f"{platform.system()} {platform.release()}",
        cpu_cores=cores,
        cpu_speed_mhz=_cpu_speed_mhz(),
        total_ram_gb=ram_gb,
        free_disk_gb=round(shutil.disk_usage(ROOT_DIR).free / 1024**3, 2),
        has_gpu=has_gpu,
        tier=tier.value,
    )


_PRESET_KEYS = (
    "brain_model whisper_model whisper_compute_type whisper_threads whisper_lazy_load "
    "beam_size history_turns max_reasoning_steps voice_quality tts_idle_unload_minutes "
    "max_listening_ram_mb"
).split()

_TIER_PRESETS: dict[str, tuple[Any, ...]] = {
    "low": ("qwen2.5-coder:3b", "tiny.en", "int8", None, True, 1, 20, 4, "medium", 10, 1200),
    "medium": ("qwen2.5-coder:3b", "base.en", "int8", None, False, 3, 30, 5, "medium", 0, 2000),
    "high": ("qwen2.5-coder:7b", "medium.en", "float16", None, False, 5, 50, 6, "high", 0, 4000),
}


def _build_config(profile: DeviceProfile) -> AssistantConfig:
    tier = DeviceTier(profile.tier)
    values = list(_TIER_PRESETS[tier.value])
    if tier is DeviceTier.LOW:
        values[0] = "tinyllama" if profile.total_ram_gb < 4.0 else values[0]
        values[3] = max(1, profile.cpu_cores // 2)
    else:
        values[3] = profile.cpu_cores
    if tier is DeviceTier.HIGH:
        values[1] = "medium.en" if profile.has_gpu else "small.en"
        values[2] = "float16" if profile.has_gpu else "int8"
    return AssistantConfig(tier=tier.value, **dict(zip(_PRESET_KEYS, values, strict=False)))


def _write_profile(profile: DeviceProfile) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROFILE_PATH.write_text(json.dumps(asdict(profile), indent=2), encoding="utf-8")


_CONFIG: AssistantConfig | None = None


def get_config() -> AssistantConfig:
    """Profile this machine fresh (once per process) and return the config."""
    global _CONFIG
    if _CONFIG is None:
        profile = _profile_device()
        _write_profile(profile)
        _CONFIG = _build_config(profile)
    return _CONFIG


def tier_announcement(tier: str) -> str:
    if tier == DeviceTier.LOW.value:
        return "I've checked this machine; I'll run lean."
    if tier == DeviceTier.MEDIUM.value:
        return "I've checked this machine; I'll run with a comfortable middle ground."
    return "I've checked this machine; I can run at full depth here."
