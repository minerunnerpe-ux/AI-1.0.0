"""Microphone capture with a two-gate system, plus faster-whisper transcription."""

from __future__ import annotations

import queue
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Any

import numpy as np

from config import AssistantConfig
from logger import get_logger

SAMPLE_RATE = 16000
FRAME_SECONDS = 0.03
SPEECH_FORMAT = np.float32

_log = get_logger("voice_in")


def rms_energy(frame: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(frame))))


def zero_cross_rate(frame: np.ndarray) -> float:
    if frame.size < 2:
        return 0.0
    crossings = np.sum(np.abs(np.diff(np.sign(frame))) > 0)
    return float(crossings) / float(frame.size - 1)


def passes_acoustic_gate(frame: np.ndarray, cfg: AssistantConfig) -> bool:
    """Gate one: reject silence, clicks (very high ZCR) and fans (low RMS)."""
    rate = zero_cross_rate(frame)
    return (
        rms_energy(frame) >= cfg.min_speech_rms
        and cfg.min_zero_cross_rate <= rate <= cfg.max_zero_cross_rate
    )


class VoiceIn:
    def __init__(self, cfg: AssistantConfig, wake_words: list[str]) -> None:
        self.cfg = cfg
        self.wake_words = [word.lower() for word in wake_words]
        self.utterances: queue.Queue[np.ndarray] = queue.Queue()
        self.level_callback: Callable[[float], None] | None = None
        self._frames: queue.Queue[np.ndarray] = queue.Queue()
        self._pre_buffer: deque[np.ndarray] = deque(
            maxlen=max(1, int(cfg.pre_buffer_seconds / FRAME_SECONDS))
        )
        self._utterance: list[np.ndarray] = []
        self._silence_frames = 0
        self._in_speech = False
        self._stream: Any | None = None
        self._thread: threading.Thread | None = None
        self._paused = threading.Event()
        self._model: Any | None = None
        self._running = False

    def start(self) -> None:
        import sounddevice as sd

        self._running = True
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype=SPEECH_FORMAT,
            blocksize=int(FRAME_SECONDS * SAMPLE_RATE),
            callback=self._on_audio,
        )
        self._stream.start()
        self._thread = threading.Thread(target=self._listener, daemon=True)
        self._thread.start()
        if not self.cfg.whisper_lazy_load:
            self._ensure_model()
        _log.info(
            "listening started (%s whisper model, lazy=%s)",
            self.cfg.whisper_model,
            self.cfg.whisper_lazy_load,
        )

    def stop(self) -> None:
        self._running = False
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def pause_capture(self) -> None:
        self._paused.set()

    def resume_capture(self) -> None:
        self._paused.clear()
        with self._pre_buffer.mutex:
            self._pre_buffer.clear()
        self._utterance.clear()
        self._in_speech = False

    def _on_audio(self, indata: np.ndarray, frames: int, time_info: object, status: object) -> None:
        del frames, time_info
        if status:
            _log.warning("audio stream status: %s", status)
        self._frames.put(indata[:, 0].copy())

    def _listener(self) -> None:
        while self._running:
            try:
                frame = self._frames.get(timeout=0.5)
            except queue.Empty:
                continue
            if self._paused.is_set():
                continue
            self._feed(frame)

    def _feed(self, frame: np.ndarray) -> None:
        if self.level_callback is not None:
            self.level_callback(rms_energy(frame))
        speech = passes_acoustic_gate(frame, self.cfg)
        if not self._in_speech:
            self._pre_buffer.append(frame)
            if speech:
                self._in_speech = True
                self._silence_frames = 0
                self._utterance = list(self._pre_buffer)
            return
        self._utterance.append(frame)
        self._silence_frames = 0 if speech else self._silence_frames + 1
        tail_frames = int(self.cfg.silence_tail_seconds / FRAME_SECONDS)
        spoken = sum(part.size for part in self._utterance) / SAMPLE_RATE
        if self._silence_frames >= tail_frames or spoken >= self.cfg.max_utterance_seconds:
            self._emit()

    def _emit(self) -> None:
        audio = np.concatenate(self._utterance).astype(SPEECH_FORMAT)
        self._in_speech = False
        self._utterance = []
        self._silence_frames = 0
        self.utterances.put(audio)

    def next_utterance(self, timeout: float | None = None) -> np.ndarray | None:
        try:
            return self.utterances.get(timeout=timeout)
        except queue.Empty:
            return None

    def wake_word_in(self, text: str) -> str | None:
        lowered = text.lower()
        for word in self.wake_words:
            if word in lowered:
                return word
        return None

    def _ensure_model(self) -> Any:
        if self._model is None:
            from faster_whisper import WhisperModel

            _log.info("loading whisper model %s", self.cfg.whisper_model)
            self._model = WhisperModel(
                self.cfg.whisper_model,
                device=self.cfg.whisper_device,
                compute_type=self.cfg.whisper_compute_type,
                cpu_threads=self.cfg.whisper_threads,
            )
        return self._model

    def transcribe(self, audio: np.ndarray) -> str:
        model = self._ensure_model()
        segments, _info = model.transcribe(
            audio,
            language="en",
            beam_size=self.cfg.beam_size,
            vad_filter=True,
            condition_on_previous_text=False,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()


def self_test(cfg: AssistantConfig, seconds: float) -> None:
    ear = VoiceIn(cfg, wake_words=["hey you"])
    ear.start()
    print(f"Speak for up to {seconds:.0f}s; gates and transcription will print below.")
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        audio = ear.next_utterance(timeout=max(0.5, deadline - time.monotonic()))
        if audio is None:
            continue
        print(f"captured {audio.size / SAMPLE_RATE:.1f}s; transcribing...")
        print("you said:", ear.transcribe(audio))
    ear.stop()


if __name__ == "__main__":
    import config

    self_test(config.get_config(), seconds=20.0)
