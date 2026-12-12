"""Unprompted in-character thoughts during daytime quiet, never mid-task."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime

from brain import tolerant_json
from config import AssistantConfig
from logger import get_logger
from memory import MemoryStore
from persona import STYLE_RULES
from soul import SoulState

DAY_START_HOUR = 8
DAY_END_HOUR = 22
CHECK_INTERVAL_SECONDS = 30

_log = get_logger("inner_life")


def quiet_minutes_since(last_exchange: str) -> float:
    if not last_exchange:
        return 1e9
    try:
        last = datetime.fromisoformat(last_exchange)
    except ValueError:
        return 1e9
    return (datetime.now(UTC) - last).total_seconds() / 60


class InnerLife:
    def __init__(
        self,
        cfg: AssistantConfig,
        soul: SoulState,
        memory: MemoryStore,
        thinker: Callable[[str], str],
        speaker: Callable[[str], None],
    ) -> None:
        self.cfg = cfg
        self.soul = soul
        self.memory = memory
        self.thinker = thinker
        self.speaker = speaker
        self._last_thought = time.monotonic()
        self._busy = threading.Event()
        self._stopped = threading.Event()
        self._thread: threading.Thread | None = None

    def set_busy(self, busy: bool) -> None:
        if busy:
            self._busy.set()
        else:
            self._busy.clear()

    def start(self) -> None:
        self._stopped.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        _log.info("inner life thread started")

    def stop(self) -> None:
        self._stopped.set()

    def _loop(self) -> None:
        while not self._stopped.wait(CHECK_INTERVAL_SECONDS):
            try:
                self.maybe_think()
            except (OSError, ValueError) as error:
                _log.warning("inner life tick failed: %s", error)

    def _is_daytime(self) -> bool:
        hour = datetime.now().hour
        return DAY_START_HOUR <= hour < DAY_END_HOUR

    def maybe_think(self) -> str | None:
        """Speak one unprompted thought when every condition allows it."""
        if self._busy.is_set() or not self._is_daytime():
            return None
        if quiet_minutes_since(self.soul.state.last_exchange) < self.cfg.inner_life_quiet_minutes:
            return None
        if (time.monotonic() - self._last_thought) < self.cfg.inner_life_interval_minutes * 60:
            return None
        prompt = (
            f"{STYLE_RULES}\n\n{self.soul.as_prompt()}\n\n"
            "You have been quiet for a while. Generate ONE short unprompted "
            "in-character thought that fits your mood and energy. JSON reply "
            "action only, no more than two sentences."
        )
        parsed = tolerant_json(self.thinker(prompt)) or {}
        thought = str(parsed.get("speech") or "").strip()
        if not thought:
            return None
        self.memory.add_journal_entry(f"[inner] {thought}")
        self.speaker(thought)
        self._last_thought = time.monotonic()
        _log.info("spoke an unprompted thought")
        return thought
