"""Persistent inner state: mood, energy, interaction count, and birthday."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path

from logger import get_logger

_log = get_logger("soul")

_PRAISE_PHRASES = (
    "thank",
    "thanks",
    "great job",
    "well done",
    "good job",
    "awesome",
    "nice work",
    "love you",
    "you helped",
    "perfect",
    "brilliant",
)
_DISTRESS_PHRASES = (
    "bad day",
    "rough day",
    "tired",
    "stressed",
    "sad",
    "exhausted",
    "awful",
    "upset",
    "anxious",
    "overwhelmed",
    "hurts",
    "lonely",
)
_DEEP_PHRASES = (
    "why do",
    "what if",
    "meaning of",
    "conscious",
    "do you think",
    "wonder",
    "existence",
    "imagine",
    "philosophy",
    "who are you really",
)


class Mood(Enum):
    STEADY = "steady"
    CURIOUS = "curious"
    PLAYFUL = "playful"
    PROTECTIVE = "protective"
    QUIET = "quiet"


@dataclass
class Soul:
    mood: str = Mood.STEADY.value
    energy: float = 0.8
    interaction_count: int = 0
    birthday: str = ""
    last_exchange: str = ""


class SoulState:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._soul = self._load()

    def _load(self) -> Soul:
        if not self._path.exists():
            _log.info("a soul is born at %s", datetime.now(UTC).isoformat())
            return Soul(birthday=datetime.now(UTC).isoformat())
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
            return Soul(
                mood=payload.get("mood", Mood.STEADY.value),
                energy=float(payload.get("energy", 0.8)),
                interaction_count=int(payload.get("interaction_count", 0)),
                birthday=payload.get("birthday", ""),
                last_exchange=payload.get("last_exchange", ""),
            )
        except (OSError, ValueError, TypeError):
            return Soul(birthday=datetime.now(UTC).isoformat())

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(asdict(self._soul), indent=2), encoding="utf-8")

    @property
    def state(self) -> Soul:
        return self._soul

    def recover_energy(self) -> None:
        """Restore energy for time spent asleep since the last exchange."""
        if not self._soul.last_exchange:
            return
        try:
            last = datetime.fromisoformat(self._soul.last_exchange)
        except ValueError:
            return
        hours_resting = max(0.0, (datetime.now(UTC) - last).total_seconds() / 3600)
        self._soul.energy = min(1.0, self._soul.energy + 0.1 * hours_resting)
        if self._soul.mood == Mood.QUIET.value and self._soul.energy >= 0.4:
            self._soul.mood = Mood.STEADY.value

    def observe(self, user_text: str) -> bool:
        """Let the conversation move the inner state; True if the mood changed."""
        lowered = user_text.lower()
        before = self._soul.mood
        self._soul.interaction_count += 1
        self._soul.energy = max(0.1, self._soul.energy - 0.02)
        if any(phrase in lowered for phrase in _PRAISE_PHRASES):
            self._soul.energy = min(1.0, self._soul.energy + 0.07)
            self._soul.mood = Mood.PLAYFUL.value
        elif any(phrase in lowered for phrase in _DISTRESS_PHRASES):
            self._soul.mood = Mood.PROTECTIVE.value
        elif any(phrase in lowered for phrase in _DEEP_PHRASES):
            self._soul.mood = Mood.CURIOUS.value
        if self._soul.energy < 0.3 and self._soul.mood != Mood.PROTECTIVE.value:
            self._soul.mood = Mood.QUIET.value
        self._soul.last_exchange = datetime.now(UTC).isoformat()
        changed = before != self._soul.mood
        if changed:
            _log.info("mood shifted %s -> %s", before, self._soul.mood)
        return changed

    def as_prompt(self) -> str:
        return (
            f"Inner state: mood {self._soul.mood}, energy "
            f"{self._soul.energy:.2f} on a 0.1-1.0 scale, "
            f"{self._soul.interaction_count} exchanges so far. "
            f"Born {self._soul.birthday or 'recently'}. "
            "Let this state color your tone without announcing it."
        )
