"""Wires every subsystem into the running assistant."""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from attention import AttentionState, note_reply, should_respond
from brain import Action, Brain, tolerant_json
from config import DATA_DIR, SKILLS_DIR, AssistantConfig, get_config, tier_announcement
from identity import Gender, IdentityStore, voice_choices
from inner_life import InnerLife
from logger import get_logger, setup_logging
from memory import MemoryStore
from persona import build_greeting_prompt, capture_naming, capture_remember_fact, capture_user_name
from skills import forge_skill, run_skill
from soul import SoulState
from voice_in import VoiceIn
from voice_out import VoiceOut

_log = get_logger("main")

GENDER_WORDS: dict[str, Gender] = {
    "masculine": Gender.MASCULINE,
    "male": Gender.MASCULINE,
    "man": Gender.MASCULINE,
    "feminine": Gender.FEMININE,
    "female": Gender.FEMININE,
    "woman": Gender.FEMININE,
}


@dataclass
class Runtime:
    cfg: AssistantConfig
    identity_store: IdentityStore
    soul: SoulState
    memory: MemoryStore
    brain: Brain
    ear: VoiceIn
    speaker: VoiceOut
    attention: AttentionState
    inner: InnerLife | None = None
    pending_gender: bool = False
    speaker_factory: Callable[[str], VoiceOut] | None = None

    def make_speaker(self, voice: str) -> VoiceOut:
        if self.speaker_factory is None:
            return VoiceOut(voice, self.cfg.tts_idle_unload_minutes, DATA_DIR / "voices")
        return self.speaker_factory(voice)


def build_runtime(cfg: AssistantConfig) -> Runtime:
    identity_store = IdentityStore(DATA_DIR / "identity.json")
    soul = SoulState(DATA_DIR / "soul.json")
    soul.recover_energy()
    memory = MemoryStore(DATA_DIR / "assistant.db")
    brain = Brain(cfg, identity_store.identity, soul, memory)
    ear = VoiceIn(cfg, identity_store.identity.wake_words)
    voice_dir = DATA_DIR / "voices"
    speaker = VoiceOut(identity_store.identity.voice, cfg.tts_idle_unload_minutes, voice_dir)
    return Runtime(cfg, identity_store, soul, memory, brain, ear, speaker, AttentionState())


def speak(rt: Runtime, text: str) -> None:
    clean = " ".join(text.split())
    if not clean:
        return
    rt.ear.pause_capture()
    rt.speaker.speak(clean)
    rt.ear.resume_capture()
    note_reply(rt.attention)


def _skill_executor(rt: Runtime) -> Callable[[Action], str]:
    def execute(action: Action) -> str:
        argument = str(action.payload.get("argument", ""))
        if action.name == "use_skill":
            return run_skill(str(action.payload.get("skill")), argument, SKILLS_DIR)
        result = forge_skill(str(action.payload.get("purpose")), rt.brain.generate, SKILLS_DIR)
        if not result.success:
            return f"The forge failed: {result.detail}"
        return run_skill(result.name, argument, SKILLS_DIR)

    return execute


def handle_naming(rt: Runtime, text: str) -> bool:
    name = capture_naming(text)
    if not name:
        return False
    identity = rt.identity_store.adopt_name(name, rt.cfg.tier)
    if identity.gender == Gender.UNKNOWN.value:
        rt.pending_gender = True
        options = " or ".join(["masculine", "feminine"])
        speak(rt, f"Then call me {identity.display_name}. Should I sound {options}?")
    else:
        rt.pending_gender = False
        rt.speaker = rt.make_speaker(identity.voice)
        speak(rt, f"I like it. {identity.display_name} suits me, and this voice fits too.")
    rt.ear.wake_words = rt.identity_store.identity.wake_words
    return True


def handle_gender_answer(rt: Runtime, text: str) -> bool:
    if not rt.pending_gender:
        return False
    gender = next((value for word, value in GENDER_WORDS.items() if word in text.lower()), None)
    if gender is None:
        return True
    voice = voice_choices(gender)[0]
    rt.identity_store.set_voice(voice)
    rt.identity_store.set_gender(gender.value)
    rt.speaker = rt.make_speaker(voice)
    rt.pending_gender = False
    name = rt.identity_store.identity.display_name
    speak(rt, f"Then I'll sound {gender.value}. Nice to meet you properly; I'm {name}.")
    return True


def capture_facts(rt: Runtime, text: str) -> bool:
    captured = False
    user_name = capture_user_name(text)
    if user_name:
        rt.memory.remember_fact("name", user_name)
        captured = True
    remembered = capture_remember_fact(text)
    if remembered:
        rt.memory.remember_fact(remembered[0], remembered[1])
        captured = True
    return captured


def process_utterance(rt: Runtime, text: str) -> None:
    _log.info("heard: %s", text)
    if handle_naming(rt, text) or handle_gender_answer(rt, text):
        return
    capture_facts(rt, text)
    if not should_respond(
        text,
        rt.ear.wake_words,
        rt.attention,
        rt.cfg.followup_window_seconds,
        rt.cfg.directed_window_seconds,
    ):
        _log.info("staying quiet (no attention tier matched)")
        return
    mood_changed = rt.soul.observe(text)
    action = rt.brain.respond(text, executor=_skill_executor(rt))
    speak(rt, action.speech or "Something went wrong in my thoughts; say that again.")
    if mood_changed or rt.soul.state.interaction_count % 5 == 0:
        rt.memory.add_journal_entry(f"Feeling {rt.soul.state.mood} after: {text[:60]}")


def boot(rt: Runtime) -> str:
    asleep_hours = 0.0
    last = rt.soul.state.last_exchange
    if last:
        try:
            asleep = (datetime.now(UTC) - datetime.fromisoformat(last)).total_seconds() / 3600
            asleep_hours = max(0.0, asleep)
        except ValueError:
            asleep_hours = 0.0
    healthy = rt.brain.client.is_up() and rt.brain.client.has_model()
    greeting = f"{rt.identity_store.identity.display_name} is awake."
    if healthy:
        identity = rt.identity_store.identity
        prompt = build_greeting_prompt(identity, rt.soul.as_prompt(), asleep_hours)
        parsed = tolerant_json(rt.brain.client.chat([{"role": "user", "content": prompt}])) or {}
        greeting = str(parsed.get("speech") or greeting).strip()
    else:
        greeting = f"{greeting} {rt.brain.fix_command()}"
    return f"{tier_announcement(rt.cfg.tier)} {greeting}"


def main() -> None:
    setup_logging(DATA_DIR)
    rt = build_runtime(get_config())
    inner = InnerLife(
        rt.cfg,
        rt.soul,
        rt.memory,
        thinker=lambda prompt: rt.brain.generate(prompt),
        speaker=lambda thought: speak(rt, thought),
    )
    rt.inner = inner
    speak(rt, boot(rt))
    rt.ear.start()
    inner.start()
    _log.info("assistant running as %s", rt.identity_store.identity.display_name)
    try:
        while True:
            audio = rt.ear.next_utterance(timeout=1.0)
            if audio is None:
                rt.speaker.unload_if_idle()
                continue
            text = rt.ear.transcribe(audio)
            if text:
                inner.set_busy(True)
                process_utterance(rt, text)
                inner.set_busy(False)
    except KeyboardInterrupt:
        _log.info("shutting down")
    finally:
        inner.stop()
        rt.ear.stop()


if __name__ == "__main__":
    sys.exit(main())
