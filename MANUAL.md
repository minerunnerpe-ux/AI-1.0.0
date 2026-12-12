# AI-1.0.0 — Your Offline Personal AI

A fully offline, self-upgrading personal AI assistant. 100% local, zero paid APIs,
zero API keys, zero cloud calls after the one-time model downloads. It listens for
its wake word, thinks with a local Ollama model, speaks with a neural voice,
remembers what you tell it, has a persistent inner life, and writes its own new
abilities when you ask for something it cannot do yet.

## Quick start (Windows)

1. Install [Python 3.11+](https://www.python.org/downloads/) (tick "Add to PATH") and
   [Ollama](https://ollama.com/download). If either is missing when you run the
   installer, it tells you and offers to open the download page.
2. Download this folder (green Code button → Download ZIP, then unzip it) and
   double-click:

```bat
INSTALL.bat
```

That single click creates the virtualenv, installs every dependency, downloads the
right local model for your hardware, registers silent autostart, and launches the
assistant. After the one-time downloads the assistant is completely offline. The
folder already contains this guide as **MANUAL.pdf**.

3. To start it by hand any day, double-click **START_ASSISTANT.bat** — it runs
   silently with no console window.

## First conversation

- It boots unnamed. Call it: "Hey you, what can you do?"
- Name it: "Your name is Ember." It picks a matching neural voice automatically and
  remembers it forever. Ambiguous names get exactly one question: "Should I sound
  masculine or feminine?"
- Tell it about you: "My name is Dana." / "Remember my favorite tea is green."
- Wake it any time with "hey you", its name, or the name spelled out ("hey E M B E R").
- Within 25 seconds of a reply it keeps listening without the wake word; for 90
  seconds it still answers clearly directed phrases; outside that it politely
  ignores background conversation and never responds to its own voice.

## What it can do

- Adaptive performance: it profiles your machine at boot (RAM, cores, GPU) and runs
  a lean, medium, or full-depth configuration, announcing which one.
- Always-on listening with a two-gate acoustic filter (energy + zero-crossing rate)
  so fans, clicks, and TV chatter are ignored.
- An inner life: mood and energy drift with how you talk to it, it keeps a private
  journal, and every ~45 quiet daytime minutes it may share a thought of its own.
- Self-forged skills: ask for something it cannot do and it writes, compiles,
  security-checks, installs, and runs a new Python skill — permanently.
- Facts and memory persist in a local SQLite database; nothing ever leaves the machine.

## Silent service mode

`service.pyw` runs with no console window, starts `ollama serve` hidden if needed,
and logs everything to `data/assistant.log`. `START_ASSISTANT.bat` launches it on
demand; register or remove autostart anytime:

```bat
python setup_windows.py --register
python setup_windows.py --unregister
python setup_windows.py --status
```

## Pre-launch audit

Verify every subsystem before the first run (compile, lint, and live smoke tests of
config, identity, memory, soul, brain, skills, voice DSP, attention, inner life):

```bat
.venv\Scripts\python audit.py
```

## Data it keeps (all local, all deletable)

| File | Purpose |
| --- | --- |
| `data/assistant.db` | Facts you asked it to remember, plus its inner journal |
| `data/identity.json` | Its name, inferred gender, chosen voice |
| `data/soul.json` | Mood, energy, interaction count, birthday |
| `data/device_profile.json` | Your hardware profile and chosen tier |
| `data/assistant.log` | Timestamped event log |
| `skills/` | The Python skills it forged for you |

## Troubleshooting

- "I'm missing my reasoning engine right now" — it will say exactly one command;
  usually `ollama serve` (not running) or `ollama pull qwen2.5-coder:3b` (model
  not downloaded).
- No sound: check the output device; the first voice run downloads one Piper voice
  into `data/voices/`.
- No listening: make sure no other app holds the microphone, then restart.
- Nothing else works: delete the `data/` folder for a factory reset (it forgets
  everything, including its name).

## This manual as PDF

```bat
.venv\Scripts\python render_manual.py
```

writes `MANUAL.pdf` next to this file, using only the standard library.

## License

MIT — see `LICENSE`. Share it freely.
