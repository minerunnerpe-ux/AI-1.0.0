"""Ollama reasoning loop: strict JSON actions, step cap, graceful degradation."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from config import AssistantConfig
from identity import Identity
from logger import get_logger
from memory import MemoryStore
from persona import build_system_prompt
from soul import SoulState

VALID_ACTIONS = ("reply", "use_skill", "forge_skill")

_log = get_logger("brain")


def tolerant_json(text: str) -> dict[str, Any] | None:
    """Extract the first JSON object, surviving markdown fences and nesting."""
    start = text.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(text)):
            char = text[index]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    try:
                        parsed = json.loads(text[start : index + 1])
                    except json.JSONDecodeError:
                        break
                    return parsed if isinstance(parsed, dict) else None
        start = text.find("{", start + 1)
    return None


@dataclass
class Action:
    name: str
    payload: dict[str, Any] = field(default_factory=dict)

    @property
    def speech(self) -> str:
        return str(self.payload.get("speech") or "").strip()


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout: float = 90.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def _get(self, path: str) -> Any | None:
        try:
            with urllib.request.urlopen(f"{self.base_url}{path}", timeout=self.timeout) as page:
                return json.loads(page.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError):
            return None

    def is_up(self) -> bool:
        return self._get("/api/tags") is not None

    def has_model(self) -> bool:
        payload = self._get("/api/tags")
        if not isinstance(payload, dict):
            return False
        names = {str(item.get("name", "")).split(":")[0] for item in payload.get("models", [])}
        return self.model.split(":")[0] in names

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        json_mode: bool = True,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if json_mode:
            payload["format"] = "json"
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as page:
            response = json.loads(page.read().decode("utf-8"))
        return str(response.get("message", {}).get("content", ""))


class Brain:
    def __init__(
        self,
        cfg: AssistantConfig,
        identity: Identity,
        soul: SoulState,
        memory: MemoryStore,
        client: OllamaClient | None = None,
    ) -> None:
        self.cfg = cfg
        self.identity = identity
        self.soul = soul
        self.memory = memory
        self.client = client or OllamaClient("http://127.0.0.1:11434", cfg.brain_model)
        self.history: deque[tuple[str, str]] = deque(maxlen=cfg.history_turns)

    def fix_command(self) -> str:
        if not self.client.is_up():
            return "Ollama is not running; start it with: ollama serve"
        return f"The model is missing; install it with: ollama pull {self.cfg.brain_model}"

    def _messages(self, user_text: str, notes: list[str]) -> list[dict[str, str]]:
        skills = [name for name in self.installed_skills()]
        system = build_system_prompt(
            self.identity,
            self.soul.as_prompt(),
            self.memory.get_facts(),
            skills,
            self.memory.recent_journal(limit=5),
        )
        messages = [{"role": "system", "content": system}]
        for user, assistant in self.history:
            messages.append({"role": "user", "content": user})
            messages.append({"role": "assistant", "content": assistant})
        for note in notes:
            messages.append({"role": "user", "content": note})
        messages.append({"role": "user", "content": user_text})
        return messages

    def generate(self, prompt: str) -> str:
        """Plain-text generation without JSON mode, used by the skill forge."""
        return self.client.chat([{"role": "user", "content": prompt}], json_mode=False)

    def installed_skills(self) -> list[str]:
        return []

    def respond(
        self,
        user_text: str,
        executor: Callable[[Action], str] | None = None,
    ) -> Action:
        if not self.client.is_up() or not self.client.has_model():
            return Action(
                "reply",
                {"speech": f"I'm missing my reasoning engine right now. {self.fix_command()}"},
            )
        notes: list[str] = []
        for _step in range(max(1, self.cfg.max_reasoning_steps)):
            content = self.client.chat(self._messages(user_text, notes))
            parsed = tolerant_json(content) or {}
            action_name = str(parsed.get("action", "reply"))
            if action_name not in VALID_ACTIONS:
                action_name = "reply"
            action = Action(action_name, parsed)
            if action_name == "reply" or executor is None:
                self._remember(user_text, action)
                return action
            notes.append(f"Skill result: {executor(action)}")
        fallback = "I could not finish that thought cleanly; ask me again in a moment."
        self._remember(user_text, Action("reply", {"speech": fallback}))
        return Action("reply", {"speech": fallback})

    def _remember(self, user_text: str, action: Action) -> None:
        speech = action.speech or "(acted silently)"
        self.history.append((user_text, speech))
