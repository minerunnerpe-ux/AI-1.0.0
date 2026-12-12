# AI-1.0.0 — Your Offline Personal AI

A fully offline, self-upgrading personal AI assistant. 100% local, zero paid APIs,
zero API keys, zero cloud calls after the one-time model downloads. It listens for
its wake word, thinks with a local Ollama model, speaks with a neural voice,
remembers what you tell it, has a persistent inner life, and writes its own new
abilities when you ask for something it cannot do yet.

## Quick start (Windows)

1. Download this folder (green Code button → Download ZIP, then unzip it) and
   double-click:

```bat
INSTALL.bat
```

A setup wizard window opens. Click **INSTALL EVERYTHING** — that single button
does all of it: if Python or Ollama are missing, the wizard's bootstrap fetches
and installs both silently (no browser, no accounts; you only need internet for
these one-time downloads); then it creates the private environment, installs
every package, downloads the right local model for your hardware, and
health-checks every subsystem, showing live progress and a log the whole time.

2. Three more clicks in the same window, all optional:
   - **ALLOW AUTOSTART RIGHT AWAY** — it wakes silently with Windows.
   - **CREATE LAUNCHER PROGRAM** — installs an "AI-1.0.0 Assistant" launcher on
     your Desktop and in the Start Menu, like a game launcher; double-click it
     any time to bring the assistant up.
   - **LAUNCH THE ASSISTANT** — starts it immediately.

After that the assistant is completely offline. The folder already contains
this guide as **MANUAL.pdf**. To start it later by hand, use the Desktop
launcher or double-click **START_ASSISTANT.bat**.

## The HUD

The assistant opens a futuristic J.A.R.V.I.S.-style window: a glowing
arc-reactor core whose ring pulses with your voice level, rotating gold and
cyan rings, a radar sweep, and a side panel with its name, state (listening /
thinking / speaking), mood, energy bar, hardware tier, and a live clock. The
conversation log sits below, with a text box — you can talk to it out loud or
just type; both channels are equal. Close the window and it shuts down cleanly.
If tkinter is unavailable (rare), it falls back to headless mode; you can also
force headless with `python main.py --headless`.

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
