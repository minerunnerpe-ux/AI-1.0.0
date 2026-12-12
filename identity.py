"""Naming ceremony, grammatical-gender classification, and voice selection."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path

_MALE_NAME_TEXT = (
    "aaron adam alexander andrew ben benjamin brandon brian carl chris christopher daniel "
    "david dmitri erik ethan felix gabriel henry hugo ivan jack jacob james jason john "
    "jonathan joshua justin karl kevin lars leo liam logan lucas mark mason matthew max "
    "michael nathan nicholas nick noah oliver owen pavel robert ryan samuel thomas tim tom "
    "tyler william"
)
_FEMALE_NAME_TEXT = (
    "abigail alexandra alice amelia anna anya ashley aurora carla chloe clara diana eleanor "
    "elena elizabeth emily emma erica fiona grace greta hannah hazel irina isabella jessica "
    "julia kate katie laura lena lily lucy maria marie megan mia monica natalie natasha nora "
    "olga olivia rachel sarah sofia sophia stella svetlana tanya tina veronica victoria "
    "violet zoey"
)
MALE_NAMES: frozenset[str] = frozenset(_MALE_NAME_TEXT.split())
FEMALE_NAMES: frozenset[str] = frozenset(_FEMALE_NAME_TEXT.split())
FEMALE_SUFFIXES: tuple[str, ...] = ("ette", "ine", "elle", "een", "lyn", "ica", "ana", "ia", "a")
MALE_SUFFIXES: tuple[str, ...] = ("us", "io", "er", "on", "an", "o")

MALE_VOICES: dict[str, str] = {
    "low": "en_US-danny-low",
    "medium": "en_US-lessac-medium",
    "high": "en_US-ryan-high",
}
FEMALE_VOICES: dict[str, str] = {
    "low": "en_US-kathleen-low",
    "medium": "en_US-jenny-medium",
    "high": "en_US-amy-medium",
}
NEUTRAL_VOICE = "en_US-lessac-medium"


class Gender(Enum):
    MASCULINE = "masculine"
    FEMININE = "feminine"
    NEUTRAL = "neutral"
    UNKNOWN = "unknown"


def classify_gender(name: str) -> Gender:
    lowered = name.strip().lower()
    if lowered in FEMALE_NAMES:
        return Gender.FEMININE
    if lowered in MALE_NAMES:
        return Gender.MASCULINE
    for suffix in FEMALE_SUFFIXES:
        if lowered.endswith(suffix):
            return Gender.FEMININE
    for suffix in MALE_SUFFIXES:
        if lowered.endswith(suffix):
            return Gender.MASCULINE
    return Gender.UNKNOWN


def pick_voice(gender: Gender, tier: str) -> str:
    if gender is Gender.MASCULINE:
        return MALE_VOICES.get(tier, MALE_VOICES["medium"])
    if gender is Gender.FEMININE:
        return FEMALE_VOICES.get(tier, FEMALE_VOICES["medium"])
    return NEUTRAL_VOICE


def voice_choices(gender: Gender) -> list[str]:
    """Three candidate voices offered when a name's gender is ambiguous."""
    if gender is Gender.MASCULINE:
        return [MALE_VOICES["high"], MALE_VOICES["medium"], MALE_VOICES["low"]]
    if gender is Gender.FEMININE:
        return [FEMALE_VOICES["high"], FEMALE_VOICES["medium"], FEMALE_VOICES["low"]]
    return [NEUTRAL_VOICE, MALE_VOICES["high"], FEMALE_VOICES["medium"]]


def spelled_name(name: str) -> str:
    return " ".join(name.strip().lower())


@dataclass
class Identity:
    name: str | None = None
    gender: str = Gender.NEUTRAL.value
    voice: str = NEUTRAL_VOICE
    named_at: str | None = None

    @property
    def display_name(self) -> str:
        return self.name if self.name else "Unit"

    @property
    def is_named(self) -> bool:
        return bool(self.name)

    @property
    def wake_words(self) -> list[str]:
        words = ["hey you"]
        if self.name:
            lowered = self.name.strip().lower()
            spelled = spelled_name(lowered)
            words.extend([lowered, f"hey {lowered}", f"hey {spelled}", spelled])
        return words


class IdentityStore:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._identity = self._load()

    def _load(self) -> Identity:
        if not self._path.exists():
            return Identity()
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
            return Identity(
                name=payload.get("name"),
                gender=payload.get("gender", Gender.NEUTRAL.value),
                voice=payload.get("voice", NEUTRAL_VOICE),
                named_at=payload.get("named_at"),
            )
        except (OSError, ValueError, TypeError):
            return Identity()

    @property
    def identity(self) -> Identity:
        return self._identity

    def adopt_name(self, name: str, tier: str) -> Identity:
        """Run the naming ceremony: classify gender, auto-pick a matching voice."""
        clean = name.strip()
        gender = classify_gender(clean)
        voice = NEUTRAL_VOICE if gender is Gender.UNKNOWN else pick_voice(gender, tier)
        self._identity = Identity(
            name=clean,
            gender=gender.value,
            voice=voice,
            named_at=datetime.now(UTC).isoformat(),
        )
        self._save()
        return self._identity

    def set_voice(self, voice: str) -> Identity:
        self._identity.voice = voice
        self._save()
        return self._identity

    def set_gender(self, gender: str) -> Identity:
        self._identity.gender = gender
        self._save()
        return self._identity

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(asdict(self._identity), indent=2), encoding="utf-8")
