"""Piper neural TTS with numpy warmth DSP, played through sounddevice."""

from __future__ import annotations

import io
import time
import urllib.request
import wave
from pathlib import Path
from typing import Any

import numpy as np

from logger import get_logger

_HF_VOICE_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/{sub}/{name}.onnx"
)
_VOICE_SUBPATHS: dict[str, str] = {
    "en_US-ryan-high": "ryan/high",
    "en_US-lessac-medium": "lessac/medium",
    "en_US-danny-low": "danny/low",
    "en_US-amy-medium": "amy/medium",
    "en_US-kathleen-low": "kathleen/low",
    "en_US-jenny-medium": "jenny/medium",
}

_log = get_logger("voice_out")


def ensure_voice_files(voice: str, cache_dir: Path) -> Path:
    """Download the Piper .onnx voice and its config once; return the model path."""
    sub = _VOICE_SUBPATHS.get(voice)
    if sub is None:
        raise ValueError(f"unknown Piper voice: {voice}")
    cache_dir.mkdir(parents=True, exist_ok=True)
    model_path = cache_dir / f"{voice}.onnx"
    for suffix in (".onnx", ".onnx.json"):
        target = cache_dir / f"{voice}{suffix}"
        if target.exists() and target.stat().st_size > 0:
            continue
        url = _HF_VOICE_URL.format(sub=sub, name=voice) + suffix
        _log.info("downloading voice file %s", url)
        urllib.request.urlretrieve(url, str(target))
    return model_path


def apply_warmth(audio: np.ndarray, sample_rate: int, fade_ms: int) -> np.ndarray:
    """Tanh soft-saturation, peak normalization, then fade in/out."""
    saturated = np.tanh(audio.astype(np.float32) * 1.25)
    peak = float(np.max(np.abs(saturated)))
    normalized = saturated / peak if peak > 0 else saturated
    fade_samples = max(1, int(sample_rate * fade_ms / 1000))
    fade_samples = min(fade_samples, normalized.shape[-1] // 2)
    ramp = np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
    envelope = np.ones_like(normalized)
    envelope[..., :fade_samples] = ramp
    envelope[..., -fade_samples:] = ramp[::-1]
    return (normalized * envelope).astype(np.float32)


class VoiceOut:
    def __init__(
        self,
        voice: str,
        idle_unload_minutes: int,
        cache_dir: Path,
        fade_ms: int = 15,
    ) -> None:
        self.voice = voice
        self._idle_unload_seconds = idle_unload_minutes * 60
        self._cache_dir = cache_dir
        self._fade_ms = fade_ms
        self._voice: Any | None = None
        self._sample_rate = 22050
        self._last_used = time.monotonic()

    @property
    def is_loaded(self) -> bool:
        return self._voice is not None

    def speak(self, text: str) -> None:
        clean = " ".join(text.split())
        if not clean:
            return
        self._load()
        audio = self._synthesize(clean)
        warmed = apply_warmth(audio, self._sample_rate, self._fade_ms)
        self._play(warmed)
        self._last_used = time.monotonic()

    def unload_if_idle(self, now: float | None = None) -> bool:
        """Drop the Piper model after the idle window (used on the LOW tier)."""
        moment = time.monotonic() if now is None else now
        if self._voice is not None and moment - self._last_used >= self._idle_unload_seconds:
            self._unload()
            return True
        return False

    def _load(self) -> None:
        if self._voice is not None:
            return
        from piper import PiperVoice

        model_path = ensure_voice_files(self.voice, self._cache_dir)
        self._voice = PiperVoice.load(str(model_path), str(model_path) + ".json")
        self._sample_rate = int(self._voice.config.sample_rate)
        _log.info("piper voice %s loaded at %d Hz", self.voice, self._sample_rate)

    def _unload(self) -> None:
        self._voice = None
        _log.info("piper voice %s unloaded after idle", self.voice)

    def _synthesize(self, text: str) -> np.ndarray:
        assert self._voice is not None
        if hasattr(self._voice, "synthesize_stream_raw"):
            pcm = b"".join(self._voice.synthesize_stream_raw(text))
            return np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        buffer = io.BytesIO()
        self._voice.synthesize(text, buffer)
        buffer.seek(0)
        with wave.open(buffer, "rb") as reader:
            self._sample_rate = reader.getframerate()
            frames = reader.readframes(reader.getnframes())
        return np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0

    def _play(self, audio: np.ndarray) -> None:
        import sounddevice as sd

        sd.play(audio, self._sample_rate)
        sd.wait()


def self_test(voice: str, cache_dir: Path) -> None:
    speaker = VoiceOut(voice, idle_unload_minutes=0, cache_dir=cache_dir)
    speaker.speak("Voice check complete. I can hear the difference already.")
    print(f"spoken self-test done with voice {voice}; loaded={speaker.is_loaded}")


if __name__ == "__main__":
    import sys

    import config

    chosen = sys.argv[1] if len(sys.argv) > 1 else "en_US-lessac-medium"
    self_test(chosen, config.DATA_DIR / "voices")
