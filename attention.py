"""Three-tier human attention: name said, follow-up window, directed phrases."""

from __future__ import annotations

import time
from dataclasses import dataclass

DIRECTED_PHRASES: tuple[str, ...] = (
    "can you",
    "could you",
    "hey",
    "tell me",
    "listen",
    "remember",
    "please",
)


@dataclass
class AttentionState:
    last_reply_monotonic: float | None = None


def note_reply(state: AttentionState, now: float | None = None) -> None:
    state.last_reply_monotonic = time.monotonic() if now is None else now


def should_respond(
    text: str,
    wake_words: list[str],
    state: AttentionState,
    followup_window_seconds: int,
    directed_window_seconds: int,
    now: float | None = None,
) -> bool:
    """Tier 1: its name was said. Tier 2: recent conversation. Tier 3: directed."""
    lowered = text.lower()
    if any(word in lowered for word in wake_words):
        return True
    if state.last_reply_monotonic is None:
        return False
    moment = time.monotonic() if now is None else now
    elapsed = moment - state.last_reply_monotonic
    if elapsed <= followup_window_seconds:
        return True
    if elapsed <= directed_window_seconds:
        return any(phrase in lowered for phrase in DIRECTED_PHRASES)
    return False
