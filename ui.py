"""Futuristic JARVIS-style HUD over the assistant, built with stdlib tkinter."""

from __future__ import annotations

import math
import queue
import threading
import time
import tkinter as tk
from collections import deque
from collections.abc import Callable
from typing import Any

from config import DATA_DIR
from logger import get_logger, setup_logging

BG = "#04070d"
PANEL = "#0a1622"
GOLD = "#ffb347"
GOLD_DIM = "#6e4f22"
CYAN = "#35e0ff"
CYAN_DIM = "#1b5f70"
TEXT = "#cfefff"
MUTED = "#5a7d95"
STATE_COLORS = {"listening": CYAN, "thinking": GOLD, "speaking": "#7dffb0", "idle": MUTED}

_log = get_logger("ui")
FONT = ("Consolas", 10)
FONT_SMALL = ("Consolas", 8)
FONT_BIG = ("Consolas", 18, "bold")


class AssistantHud(tk.Tk):
    def __init__(self, rt: Any, inner: Any) -> None:
        super().__init__()
        self.rt = rt
        self.inner = inner
        self.inbox: queue.Queue[tuple[str, str]] = queue.Queue()
        self.levels: deque[float] = deque(maxlen=48)
        self.angle = 0.0
        self.counter = 0.0
        self.sweep = 0.0
        self._tick_count = 0
        self.title("AI-1.0.0")
        self.configure(bg=BG)
        self.geometry("1150x700")
        self._build_canvas()
        self._build_side_panel()
        self._build_log()
        self._boot_sequence()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_canvas(self) -> None:
        self.canvas = tk.Canvas(self, width=760, height=520, bg=BG, highlightthickness=0)
        self.canvas.pack(side="top", anchor="w", padx=14, pady=(10, 0))
        cx, cy = 380, 250
        self.cx, self.cy = cx, cy
        self.canvas.create_oval(cx - 175, cy - 175, cx + 175, cy + 175, outline=GOLD_DIM, width=1)
        self.arcs_outer = [
            self.canvas.create_arc(
                cx - 150,
                cy - 150,
                cx + 150,
                cy + 150,
                start=offset,
                extent=55,
                style="arc",
                outline=GOLD,
                width=4,
            )
            for offset in (0, 90, 180, 270)
        ]
        self.arcs_inner = [
            self.canvas.create_arc(
                cx - 115,
                cy - 115,
                cx + 115,
                cy + 115,
                start=offset,
                extent=75,
                style="arc",
                outline=CYAN_DIM,
                width=3,
            )
            for offset in (30, 150, 270)
        ]
        self.canvas.create_oval(cx - 86, cy - 86, cx + 86, cy + 86, outline=CYAN_DIM, width=1)
        self.level_ring = self.canvas.create_oval(
            cx - 60, cy - 60, cx + 60, cy + 60, outline=CYAN, width=2
        )
        self.core = self.canvas.create_oval(
            cx - 36, cy - 36, cx + 36, cy + 36, fill=PANEL, outline=GOLD, width=3
        )
        self.canvas.create_text(cx, cy, text="AI", fill=GOLD, font=FONT_BIG)
        self.sweep_line = self.canvas.create_line(cx, cy, cx + 165, cy, fill=CYAN_DIM, width=1)
        self.state_text = self.canvas.create_text(
            cx, cy + 205, text="LISTENING", fill=CYAN, font=FONT_BIG
        )

    def _build_side_panel(self) -> None:
        panel = tk.Frame(self, bg=PANEL, width=330)
        panel.pack(side="right", fill="y", padx=(0, 14), pady=10)
        self.name_label = tk.Label(panel, text=self._name_text(), fg=GOLD, bg=PANEL, font=FONT_BIG)
        self.name_label.pack(pady=(18, 0))
        tk.Label(
            panel, text="AUTONOMOUS DESKTOP UNIT - MK I", fg=MUTED, bg=PANEL, font=FONT_SMALL
        ).pack()
        self._row(panel, "STATE")
        self.state_label = tk.Label(panel, text="LISTENING", fg=CYAN, bg=PANEL, font=FONT)
        self.state_label.pack()
        self._row(panel, "MOOD")
        self.mood_label = tk.Label(
            panel, text=self.rt.soul.state.mood.upper(), fg=TEXT, bg=PANEL, font=FONT
        )
        self.mood_label.pack()
        self._row(panel, "ENERGY")
        self.energy_canvas = tk.Canvas(panel, width=200, height=10, bg=BG, highlightthickness=0)
        self.energy_canvas.pack(pady=(0, 4))
        self.energy_bar = self.energy_canvas.create_rectangle(
            0, 0, int(200 * self.rt.soul.state.energy), 10, fill=GOLD, width=0
        )
        self._row(panel, "HARDWARE")
        tk.Label(
            panel, text=f"{self.rt.cfg.tier.upper()} TIER", fg=TEXT, bg=PANEL, font=FONT
        ).pack()
        self._row(panel, "LOCAL TIME")
        self.clock_label = tk.Label(panel, text="", fg=MUTED, bg=PANEL, font=FONT)
        self.clock_label.pack()

    def _row(self, panel: tk.Frame, title: str) -> None:
        tk.Label(panel, text=title, fg=MUTED, bg=PANEL, font=FONT_SMALL).pack(pady=(12, 0))

    def _build_log(self) -> None:
        bottom = tk.Frame(self, bg=BG)
        bottom.pack(side="bottom", fill="both", expand=True, padx=14, pady=(0, 12))
        self.log = tk.Text(
            bottom,
            height=9,
            bg=PANEL,
            fg=TEXT,
            font=FONT,
            relief="flat",
            state="disabled",
            wrap="word",
            insertbackground=CYAN,
        )
        for tag, color in (("user", CYAN), ("assistant", GOLD), ("system", MUTED)):
            self.log.tag_configure(tag, foreground=color)
        self.log.pack(fill="both", expand=True)
        self.entry = tk.Entry(
            bottom, bg=PANEL, fg=CYAN, font=FONT, relief="flat", insertbackground=CYAN
        )
        self.entry.pack(fill="x", pady=(6, 0), ipady=4)
        self.entry.bind("<Return>", self._on_submit)
        self.entry.focus_set()

    def _boot_sequence(self) -> None:
        lines = (
            ("system", "BOOT SEQUENCE INITIATED"),
            ("system", f"PROFILE: {self.rt.cfg.tier.upper()} TIER - {self.rt.cfg.brain_model}"),
            ("system", "NEURAL LINK READY - ALL PROCESSING LOCAL"),
            ("system", "VOICE AND TEXT CHANNELS OPEN"),
        )
        for delay, (tag, line) in enumerate(lines, start=1):
            self.after(400 * delay, lambda t=tag, x=line: self.log_line(t, x))

    def _name_text(self) -> str:
        return " ".join(self.rt.identity_store.identity.display_name.upper())

    def log_line(self, tag: str, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", f"{text}\n", tag)
        self.log.configure(state="disabled")
        self.log.see("end")

    def _on_submit(self, _event: object) -> None:
        text = self.entry.get().strip()
        self.entry.delete(0, "end")
        if text:
            self.rt.typed.put(text)

    def _on_close(self) -> None:
        self.destroy()

    def tick(self) -> None:
        self._tick_count += 1
        self.angle = (self.angle + 1.4) % 360
        self.counter = (self.counter - 2.2) % 360
        self.sweep = (self.sweep + 2.6) % 360
        for index, arc in enumerate(self.arcs_outer):
            self.canvas.itemconfigure(arc, start=(self.angle + index * 90) % 360)
        for index, arc in enumerate(self.arcs_inner):
            self.canvas.itemconfigure(arc, start=(self.counter + index * 120) % 360)
        radians = math.radians(self.sweep)
        self.canvas.coords(
            self.sweep_line,
            self.cx,
            self.cy,
            self.cx + 165 * math.cos(radians),
            self.cy - 165 * math.sin(radians),
        )
        pulse = 3 + abs(math.sin(time.monotonic() * 1.5)) * 2
        self.canvas.itemconfigure(self.core, width=int(pulse))
        level = min(1.0, (sum(self.levels) / len(self.levels)) * 9) if self.levels else 0.0
        radius = 58 + level * 26
        cx, cy = self.cx, self.cy
        self.canvas.coords(self.level_ring, cx - radius, cy - radius, cx + radius, cy + radius)
        self._drain_events()
        self.clock_label.configure(text=time.strftime("%H:%M:%S"))
        name = self._name_text()
        if self.name_label.cget("text") != name:
            self.name_label.configure(text=name)
        self.after(45, self.tick)

    def _drain_events(self) -> None:
        while True:
            try:
                kind, value = self.inbox.get_nowait()
            except queue.Empty:
                return
            if kind == "user":
                self.log_line("user", f"> {value}")
            elif kind == "assistant":
                self.log_line("assistant", value)
            elif kind == "state":
                self.state_label.configure(text=value.upper(), fg=STATE_COLORS.get(value, TEXT))
                self.canvas.itemconfigure(
                    self.state_text, text=value.upper(), fill=STATE_COLORS.get(value, TEXT)
                )
            elif kind == "mood":
                mood, energy = value.split("|", 1)
                self.mood_label.configure(text=mood.upper())
                self.energy_canvas.coords(self.energy_bar, 0, 0, int(200 * float(energy)), 10)

    def boot(self, boot_text: str) -> None:
        self.log_line("assistant", boot_text)


def run_hud(rt: Any, inner: Any, loop: Callable[[Any, Any], None], boot_text: str) -> int:
    setup_logging(DATA_DIR)
    app = AssistantHud(rt, inner)
    rt.events = lambda kind, value: app.inbox.put((kind, value))
    rt.ear.level_callback = app.levels.append
    rt.ear.start()
    inner.start()

    def worker() -> None:
        try:
            rt.events("state", "speaking")
            speak_boot(rt, boot_text)
            loop(rt, inner)
        except Exception as error:  # noqa: BLE001 - HUD must always stay alive
            _log.error("assistant loop stopped: %s", error)
            app.inbox.put(("system", f"LOOP STOPPED: {error}"))
        finally:
            inner.stop()
            rt.ear.stop()
            try:
                app.after(0, app.destroy)
            except tk.TclError:
                pass

    threading.Thread(target=worker, daemon=True).start()
    app.tick()
    app.mainloop()
    return 0


def speak_boot(rt: Any, boot_text: str) -> None:
    from main import speak

    speak(rt, boot_text)
