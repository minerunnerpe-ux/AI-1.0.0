"""Pre-launch audit: compiles, lints, and smoke-tests every subsystem."""

from __future__ import annotations

import py_compile
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

import inner_life

inner_life.DAY_START_HOUR, inner_life.DAY_END_HOUR = 0, 24

ROOT = Path(__file__).resolve().parent
RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, test: Callable[[], str]) -> None:
    try:
        detail = test()
        RESULTS.append((name, True, detail))
        print(f"  PASS  {name}: {detail}")
    except Exception as error:  # noqa: BLE001 - audit must survive any subsystem failure
        RESULTS.append((name, False, str(error)))
        print(f"  FAIL  {name}: {error}")


def audit_compiles() -> str:
    files = sorted(ROOT.glob("*.py")) + sorted(ROOT.glob("*.pyw"))
    for path in files:
        py_compile.compile(str(path), doraise=True)
    return f"{len(files)} source files compile"


def audit_lint() -> str:
    for command in (["check", "."], ["format", "--check", "."]):
        result = subprocess.run(
            [sys.executable, "-m", "ruff", *command],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(f"ruff {command[0]} failed:\n{result.stdout}{result.stderr}")
    return "ruff check and format clean"


def audit_config() -> str:
    from config import get_config, tier_announcement

    cfg = get_config()
    assert cfg.brain_model and cfg.whisper_model and cfg.beam_size >= 1
    assert tier_announcement(cfg.tier).startswith("I've checked this machine")
    return f"tier={cfg.tier}, brain={cfg.brain_model}, whisper={cfg.whisper_model}"


def audit_identity() -> str:
    from identity import Gender, IdentityStore, classify_gender

    assert classify_gender("Emma") is Gender.FEMININE
    assert classify_gender("Daniel") is Gender.MASCULINE
    with tempfile.TemporaryDirectory() as tmp:
        store = IdentityStore(Path(tmp) / "identity.json")
        identity = store.adopt_name("Nova", "medium")
        assert identity.wake_words[0] == "hey you" and "nova" in identity.wake_words
        assert IdentityStore(Path(tmp) / "identity.json").identity.name == "Nova"
    return "naming ceremony and wake words persist"


def audit_memory() -> str:
    from memory import MemoryStore

    with tempfile.TemporaryDirectory() as tmp:
        store = MemoryStore(Path(tmp) / "assistant.db")
        store.remember_fact("Favorite Tea", "green")
        assert store.recall_fact("favorite tea") == "green"
        store.add_journal_entry("audit entry")
        assert store.journal_size() == 1
    return "facts upsert and journal round-trip"


def audit_soul() -> str:
    from soul import SoulState

    with tempfile.TemporaryDirectory() as tmp:
        soul = SoulState(Path(tmp) / "soul.json")
        assert soul.observe("thank you, great job!") and soul.state.mood == "playful"
    return "mood drift and persistence"


def audit_brain() -> str:
    from brain import Brain, OllamaClient, tolerant_json
    from mock_ollama import MockOllama

    assert tolerant_json('```json\n{"a": {"b": 1}}\n```') == {"a": {"b": 1}}
    with tempfile.TemporaryDirectory() as tmp:
        from config import get_config
        from identity import IdentityStore
        from memory import MemoryStore
        from soul import SoulState

        cfg = get_config()
        mock = MockOllama(
            reply='{"action": "reply", "speech": "All circuits humming."}',
            model=cfg.brain_model,
            port=21435,
        )
        mock.start()
        try:
            brain = Brain(
                cfg,
                IdentityStore(Path(tmp) / "id.json").identity,
                SoulState(Path(tmp) / "soul.json"),
                MemoryStore(Path(tmp) / "mem.db"),
                client=OllamaClient(mock.base_url, cfg.brain_model),
            )
            assert brain.respond("status check").speech == "All circuits humming."
        finally:
            mock.stop()
    return "mock-Ollama loop returns a spoken reply"


def audit_skills() -> str:
    from skills import check_source, forge_skill, run_skill

    assert check_source("import os\ndef run(a):\n    return a").startswith("SecurityError")
    module = (
        "import math\n\ndef run(argument: str) -> str:\n"
        "    return str(len(argument) + math.floor(0.5))\n"
    )
    directory = Path(tempfile.mkdtemp())
    result = forge_skill("audit echo length", lambda prompt: module, directory)
    assert result.success and run_skill(result.name, "abcd", directory) == "4"
    return f"security scan + forged skill runs ({result.name})"


def audit_voice() -> str:
    from voice_out import apply_warmth

    tone = (0.5 * np.sin(2 * np.pi * 200.0 * np.arange(8000) / 8000)).astype(np.float32)
    warmed = apply_warmth(tone * 20.0, 8000, fade_ms=10)
    assert float(np.max(np.abs(warmed))) <= 1.0 and abs(float(warmed[0])) < 0.01
    return "warmth DSP peaks at 1.0 with faded edges"


def audit_attention() -> str:
    from attention import AttentionState, note_reply, should_respond

    state = AttentionState()
    note_reply(state, now=0.0)
    assert should_respond("x", ["hey you"], state, 25, 90, now=10.0)
    assert not should_respond("x", ["hey you"], state, 25, 90, now=999.0)
    return "three-tier gating"


def audit_inner_life() -> str:
    from config import get_config
    from inner_life import InnerLife
    from memory import MemoryStore
    from soul import SoulState

    with tempfile.TemporaryDirectory() as tmp:
        soul = SoulState(Path(tmp) / "soul.json")
        inner = InnerLife(
            get_config(),
            soul,
            MemoryStore(Path(tmp) / "mem.db"),
            thinker=lambda prompt: '{"action": "reply", "speech": "A quiet thought."}',
            speaker=lambda text: None,
        )
        inner._last_thought = time.monotonic() - 46 * 60
        assert inner.maybe_think() == "A quiet thought."
    return "thought generation with all gates"


def main() -> int:
    print("=== assistant audit ===")
    for name, test in (
        ("compile", audit_compiles),
        ("lint", audit_lint),
        ("config", audit_config),
        ("identity", audit_identity),
        ("memory", audit_memory),
        ("soul", audit_soul),
        ("brain", audit_brain),
        ("skills", audit_skills),
        ("voice-dsp", audit_voice),
        ("attention", audit_attention),
        ("inner-life", audit_inner_life),
    ):
        check(name, test)
    failures = [name for name, ok, _detail in RESULTS if not ok]
    print(f"=== {len(RESULTS) - len(failures)}/{len(RESULTS)} subsystems healthy ===")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
