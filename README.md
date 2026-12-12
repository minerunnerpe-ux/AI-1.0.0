# AI-1.0.0

A fully offline, self-upgrading personal AI assistant for your desktop. Wake-word
listening, local reasoning (Ollama), neural speech (Piper), persistent memory, an
inner life, and the ability to write its own new skills. No cloud, no API keys, no
telemetry — after one-time setup it never touches the network again.

See **[MANUAL.md](MANUAL.md)** for the full user manual (or render it with
`python render_manual.py` to get `MANUAL.pdf`).

## Quick start (Windows)

```bat
git clone https://github.com/minerunnerpe-ux/AI-1.0.0.git
cd AI-1.0.0
python setup_windows.py --register
.venv\Scripts\python main.py
```

Requires Python 3.11+ and [Ollama](https://ollama.com/download). On other systems
use `./install.sh` and `python main.py` — the code is OS-clean where possible.

## Talk to it

- "Hey you, what can you do?" — it boots as **Unit**, unnamed.
- "Your name is Ember." — the naming ceremony: it adopts the name, infers the
  gender, switches to a matching neural voice, and remembers all of it.
- "Remember my favorite tea is green." — permanent local memory.
- Ask for anything; if it lacks the ability, it forges a new Python skill on the
  spot and keeps it.

## Verify before first launch

```bat
.venv\Scripts\python audit.py
```

compiles, lints, and smoke-tests every subsystem and prints a health line per one.

## Architecture

One responsibility per file: `config.py` (hardware profiling → tier knobs),
`identity.py` (naming/gender/voice), `memory.py` (SQLite, WAL), `soul.py` (inner
state), `persona.py` (character + action protocol), `brain.py` (Ollama JSON-action
loop), `skills.py` (the forge), `attention.py` (three-tier listening),
`voice_in.py` / `voice_out.py` (two-gate capture, warmth DSP), `inner_life.py`
(unprompted thoughts), `main.py` (wiring), `service.pyw` (silent Windows service),
`setup_windows.py`, `audit.py`.

## License

MIT.
