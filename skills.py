"""Self-forging skills: generate, verify, install, and run Python abilities."""

from __future__ import annotations

import ast
import importlib.util
import inspect
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from config import SKILLS_DIR
from logger import get_logger

ALLOWED_MODULES: frozenset[str] = frozenset(
    {
        "base64",
        "calendar",
        "collections",
        "datetime",
        "decimal",
        "difflib",
        "fractions",
        "hashlib",
        "itertools",
        "json",
        "math",
        "random",
        "re",
        "statistics",
        "string",
        "textwrap",
        "time",
        "unicodedata",
        "uuid",
        "zlib",
    }
)
FORBIDDEN_CALLS: frozenset[str] = frozenset(
    {"eval", "exec", "open", "compile", "__import__", "globals", "vars", "getattr"}
)

FORGE_PROMPT = (
    "Write one complete Python module for this ability: {purpose}\n"
    "It must define exactly: def run(argument: str) -> str\n"
    "Use only these standard library modules: none or {allowed}.\n"
    "No network access, no file or directory access, no shell, no eval, no exec.\n"
    "Return only the Python source code, no explanations."
)

_log = get_logger("skills")


@dataclass
class ForgeResult:
    success: bool
    name: str
    detail: str


def installed_skills(directory: Path = SKILLS_DIR) -> list[str]:
    if not directory.exists():
        return []
    return sorted(path.stem for path in directory.glob("*.py"))


def safe_name(purpose: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", purpose.lower())[:30].strip("_")
    return slug or "skill"


def extract_code(text: str) -> str:
    fenced = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.DOTALL)
    return fenced.group(1).strip() if fenced else text.strip()


def check_source(source: str) -> str | None:
    """Return an error string, or None when the module is acceptable."""
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return f"SyntaxError: {error.msg} (line {error.lineno})"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_MODULES:
                    return f"SecurityError: module '{alias.name}' is not allowed"
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root not in ALLOWED_MODULES:
                return f"SecurityError: module '{node.module}' is not allowed"
        elif isinstance(node, ast.Call):
            target = node.func
            name = ""
            if isinstance(target, ast.Name):
                name = target.id
            elif isinstance(target, ast.Attribute):
                name = target.attr
            if name in FORBIDDEN_CALLS:
                return f"SecurityError: {name}() is not allowed"
    try:
        compile(source, "<skill>", "exec")
    except (SyntaxError, ValueError) as error:
        return f"CompileError: {error}"
    if not any(isinstance(node, ast.FunctionDef) and node.name == "run" for node in tree.body):
        return "ModuleError: the module must define run(argument: str) -> str"
    return None


def forge_skill(
    purpose: str,
    generator: Callable[[str], str],
    directory: Path = SKILLS_DIR,
    attempts: int = 3,
) -> ForgeResult:
    """Generate a skill, verify it, retry with the compiler error, install it."""
    name = safe_name(purpose)
    prompt = FORGE_PROMPT.format(purpose=purpose, allowed=", ".join(sorted(ALLOWED_MODULES)))
    error: str | None = None
    for _attempt in range(max(1, attempts)):
        request = prompt
        if error is not None:
            request = (
                f"{prompt}\n\nThe previous attempt failed:\n{error}\n"
                "Return the corrected full module."
            )
        source = extract_code(generator(request))
        error = check_source(source)
        if error is None:
            directory.mkdir(parents=True, exist_ok=True)
            path = directory / f"{name}.py"
            path.write_text(source, encoding="utf-8")
            _log.info("forged skill '%s' from purpose: %s", name, purpose)
            return ForgeResult(True, name, f"installed at {path.name}")
    return ForgeResult(False, name, error or "unknown forge failure")


def run_skill(name: str, argument: str, directory: Path = SKILLS_DIR) -> str:
    path = directory / f"{name}.py"
    if not path.exists():
        raise FileNotFoundError(f"no skill named {name}")
    spec = importlib.util.spec_from_file_location(f"assistant_skill_{name}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load skill {name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    entry = getattr(module, "run", None)
    if not callable(entry):
        raise AttributeError(f"skill {name} defines no run()")
    parameters = inspect.signature(entry).parameters
    if len(parameters) != 1:
        raise TypeError(f"skill {name} run() must take exactly one argument")
    return str(entry(argument))
