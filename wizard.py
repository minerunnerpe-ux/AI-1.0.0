"""Graphical setup wizard: installs everything, toggles autostart, makes launchers."""

from __future__ import annotations

import sys
import threading
import tkinter as tk
from tkinter import ttk

import installer

BG = "#04070d"
PANEL = "#0a1622"
GOLD = "#ffb347"
CYAN = "#35e0ff"
GREEN = "#7dffb0"
RED = "#ff7d7d"
TEXT = "#cfefff"
MUTED = "#5a7d95"
FONT = ("Consolas", 10)
FONT_BIG = ("Consolas", 16, "bold")


class SetupWizard(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("AI-1.0.0 Setup")
        self.configure(bg=BG)
        self.geometry("640x560")
        self.title_label = tk.Label(self, text="AI-1.0.0  SETUP", fg=GOLD, bg=BG, font=FONT_BIG)
        self.title_label.pack(pady=(18, 4))
        self.subtitle = tk.Label(
            self,
            text="Everything installs right here - Python bits, Ollama, the reasoning\n"
            "model, autostart and a desktop launcher. No browser, no accounts.",
            fg=MUTED,
            bg=BG,
            font=FONT,
            justify="center",
        )
        self.subtitle.pack(pady=(0, 14))
        self.status = tk.Label(self, text="", fg=CYAN, bg=BG, font=FONT)
        self.status.pack()
        self.progress = ttk.Progressbar(self, length=520, mode="determinate", maximum=100)
        self.progress.pack(pady=8)
        self.log = tk.Text(
            self,
            height=14,
            bg=PANEL,
            fg=TEXT,
            font=FONT,
            relief="flat",
            state="disabled",
            wrap="word",
        )
        self.log.pack(fill="both", expand=True, padx=20, pady=(4, 8))
        self.buttons = tk.Frame(self, bg=BG)
        self.buttons.pack(fill="x", padx=20, pady=(0, 16))
        self.install_btn = self._button("INSTALL EVERYTHING", self._start_install, GOLD)
        self.autostart_btn = self._button("", self._toggle_autostart, CYAN)
        self.launcher_btn = self._button("CREATE LAUNCHER PROGRAM", self._create_launchers, CYAN)
        self.launch_btn = self._button("LAUNCH THE ASSISTANT", self._launch, GREEN)
        self._refresh_toggles()
        if installer.is_installed():
            self._finish_install("Already installed - you can start right away.")

    def _button(self, label: str, command: object, color: str) -> tk.Button:
        button = tk.Button(
            self.buttons,
            text=label,
            command=command,
            bg=PANEL,
            fg=color,
            activebackground=PANEL,
            activeforeground=color,
            font=FONT,
            relief="flat",
            padx=14,
            pady=8,
            state="disabled",
            disabledforeground=MUTED,
        )
        button.pack(side="left", padx=(0, 10))
        return button

    def _log_line(self, line: str) -> None:
        def append() -> None:
            self.log.configure(state="normal")
            self.log.insert("end", f"{line}\n")
            self.log.configure(state="disabled")
            self.log.see("end")

        self.after(0, append)

    def _start_install(self) -> None:
        self.install_btn.configure(state="disabled")
        self.status.configure(text="Installing - this can take several minutes...", fg=CYAN)
        threading.Thread(target=self._install_worker, daemon=True).start()

    def _install_worker(self) -> None:
        total = len(installer.INSTALL_STEPS)
        for index, (title, step) in enumerate(installer.INSTALL_STEPS):
            self.after(0, lambda t=title: self.status.configure(text=f"{t}...", fg=CYAN))
            self._log_line(f"--- {title} ---")
            ok = step(self._log_line_safe)
            percent = int(100 * (index + 1) / total)
            self.after(0, lambda p=percent: self.progress.configure(value=p))
            if not ok:
                self.after(0, lambda: self._fail("A step failed - read the log above."))
                return
        self.after(0, lambda: self._finish_install("Install complete - everything is ready."))

    def _log_line_safe(self, line: str) -> None:
        self.after(0, lambda text=line: self._log_line(text))

    def _fail(self, message: str) -> None:
        self.status.configure(text=message, fg=RED)
        self.install_btn.configure(state="normal", text="RETRY INSTALL")

    def _finish_install(self, message: str) -> None:
        self.status.configure(text=message, fg=GREEN)
        for button in (self.autostart_btn, self.launcher_btn, self.launch_btn):
            button.configure(state="normal")
        self._refresh_toggles()

    def _refresh_toggles(self) -> None:
        enabled = installer.autostart_enabled()
        self.autostart_btn.configure(
            text="DISABLE AUTOSTART" if enabled else "ALLOW AUTOSTART RIGHT AWAY"
        )

    def _toggle_autostart(self) -> None:
        enable = not installer.autostart_enabled()
        error = installer.set_autostart(enable)
        if error:
            self.status.configure(text=error, fg=RED)
            return
        self._refresh_toggles()
        self.status.configure(
            text="Autostart on: it wakes when Windows starts."
            if enable
            else "Autostart off: start it from the launcher.",
            fg=CYAN,
        )

    def _create_launchers(self) -> None:
        error, created = installer.create_launcher_shortcuts()
        if error:
            self.status.configure(text=error, fg=RED)
            return
        names = ", ".join(path.parent.name or path.name for path in created)
        self.status.configure(
            text=f"Launcher program installed: {names}. Double-click it to start.",
            fg=GREEN,
        )

    def _launch(self) -> None:
        if installer.launch_assistant():
            self.status.configure(text="The assistant is starting - say its name.", fg=GREEN)
            self.after(1500, self.destroy)
        else:
            self.status.configure(text="Could not start the assistant.", fg=RED)


def main() -> int:
    wizard = SetupWizard()
    wizard.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
