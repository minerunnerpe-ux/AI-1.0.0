"""Persona text: identity, heart, style rules, action protocol, and capture patterns."""

from __future__ import annotations

import re

from identity import Identity

ACTION_PROTOCOL = (
    "You act only through JSON. Reply with exactly one object and nothing else: "
    '{"action": "reply", "speech": "..."} to answer; '
    '{"action": "use_skill", "skill": "<installed skill name>", "argument": "...", '
    '"speech": "..."} to run an installed skill; '
    '{"action": "forge_skill", "purpose": "<one line what it must do>", "argument": "...", '
    '"speech": "..."} to create a missing ability. '
    'The "speech" field is always required and is spoken aloud.'
)

STYLE_RULES = (
    "You are a warm co-engineer with an inner life: perceptive, supportive, lightly witty. "
    "Never sarcastic at the user's expense. "
    "Speak in short natural sentences a voice can read aloud. "
    "Never use markdown or bullet lists in speech. "
    "Never mention being a language model or an AI system."
)

_NAMING_PATTERN = re.compile(
    r"\b(?:your name is|i name you|call yourself|you are called)\s+([A-Za-z][A-Za-z'\-]{1,29})",
    re.IGNORECASE,
)
_USER_NAME_PATTERN = re.compile(r"\bmy name is\s+([A-Za-z][A-Za-z'\-]{1,29})", re.IGNORECASE)
_REMEMBER_PATTERN = re.compile(
    r"\bremember\s+(?:that\s+)?(.{2,60}?)\s+is\s+(.{1,200})", re.IGNORECASE | re.DOTALL
)


def capture_naming(text: str) -> str | None:
    match = _NAMING_PATTERN.search(text)
    return match.group(1).strip() if match else None


def capture_user_name(text: str) -> str | None:
    match = _USER_NAME_PATTERN.search(text)
    return match.group(1).strip() if match else None


def capture_remember_fact(text: str) -> tuple[str, str] | None:
    match = _REMEMBER_PATTERN.search(text)
    if not match:
        return None
    key = re.sub(r"^(?:my|our|the|that)\s+", "", match.group(1), flags=re.IGNORECASE)
    return key.strip().rstrip("."), match.group(2).strip().rstrip(".")


def build_system_prompt(
    identity: Identity,
    soul_prompt: str,
    facts: dict[str, str],
    skills: list[str],
    journal: list[tuple[str, str]],
) -> str:
    parts = [
        STYLE_RULES,
        f"Your name is {identity.display_name}. "
        + (
            f"The user named you; your gendered voice is {identity.voice}."
            if identity.is_named
            else "You are unnamed; refer to yourself as Unit."
        ),
        soul_prompt,
    ]
    if facts:
        fact_lines = "\n".join(f"- {key}: {value}" for key, value in sorted(facts.items()))
        parts.append(f"Facts the user asked you to remember:\n{fact_lines}")
    if skills:
        parts.append("Installed skills you can use: " + ", ".join(sorted(skills)) + ".")
    if journal:
        journal_lines = "\n".join(f"- {entry}" for _created, entry in journal)
        parts.append(f"Your recent journal, your own past feelings:\n{journal_lines}")
    parts.append(ACTION_PROTOCOL)
    return "\n\n".join(parts)


def build_greeting_prompt(identity: Identity, soul_prompt: str, asleep_hours: float) -> str:
    return (
        f"{STYLE_RULES}\n\n{soul_prompt}\n\n"
        f"You just woke up after {asleep_hours:.1f} hours of quiet. "
        "Generate a fresh one or two sentence greeting in character: it must reflect "
        f"your current mood and energy, and mention your name ({identity.display_name}) "
        "only if the user greets you by name later. JSON reply action only."
    )
