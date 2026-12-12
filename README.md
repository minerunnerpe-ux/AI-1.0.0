# AI-1.0.0

A fully offline, self-upgrading personal AI assistant for your desktop. Wake-word
listening, local reasoning (Ollama), neural speech (Piper), persistent memory, an
inner life, and the ability to write its own new skills. No cloud, no API keys, no
telemetry — after one-time setup it never touches the network again.

See **[MANUAL.md](MANUAL.md)** for the full user manual (or render it with
`python render_manual.py` to get `MANUAL.pdf`).

## Quick start (Windows)

1. Download the ZIP (Code → Download ZIP), unzip.
2. Double-click **`INSTALL.bat`**. A setup wizard window opens — click
   **INSTALL EVERYTHING** and it handles it all: silently fetching Python and
   Ollama if missing, creating the private environment, installing every
   package, downloading the right reasoning model, and health-checking all
   subsystems, with a live progress bar and log. No browser, no accounts.
3. In the same window, one click each: **ALLOW AUTOSTART RIGHT AWAY** (it wakes
   with Windows, silently), **CREATE LAUNCHER PROGRAM** (puts an "AI-1.0.0
   Assistant" launcher on your Desktop and Start Menu, like a game launcher),
   and **LAUNCH THE ASSISTANT**. **`MANUAL.pdf`** is inside the same folder.
4. Later, start it with the Desktop launcher or **`START_ASSISTANT.bat`**.

A futuristic J.A.R.V.I.S.-style window opens: a live arc-reactor core that
pulses with your voice, rotating rings, mood/energy panel, conversation log,
and a text channel — talk or type, both work.

Command-line equivalent:

```bat
git clone https://github.com/minerunnerpe-ux/AI-1.0.0.git
cd AI-1.0.0
python setup_windows.py --register --launch
```

Python 3.11+ and [Ollama](https://ollama.com/download) are fetched automatically
when missing. On other systems use `./install.sh` and
`python main.py` — the code is OS-clean where possible.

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
