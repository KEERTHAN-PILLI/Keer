"""Small Tk interface with a clear microphone state and live transcript."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import ttk

from keer.core.assistant import Assistant
from keer.llm.ollama import PRIMARY_MODEL


class KeerWindow:
    def __init__(
        self, ollama_model: str = PRIMARY_MODEL, ollama_keep_alive: str | int | None = None
    ) -> None:
        self.root = tk.Tk()
        self.root.title("KEER — JARVIS Voice Assistant")
        self.root.geometry("760x580")
        self.root.minsize(620, 460)
        self.root.configure(bg="#0b1220")
        self.events: queue.SimpleQueue[tuple[str, str]] = queue.SimpleQueue()
        self.assistant: Assistant | None = None
        self.ollama_model = ollama_model
        self.ollama_keep_alive = ollama_keep_alive
        self.worker: threading.Thread | None = None
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(100, self._poll)
        # Launching KEER is the user's explicit request to start visible listening.
        self.root.after(450, self.start)

    def _build(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Keer.TButton", font=("Segoe UI", 10), padding=(14, 9))

        frame = tk.Frame(self.root, bg="#0b1220", padx=24, pady=20)
        frame.pack(fill="both", expand=True)

        tk.Label(
            frame,
            text="KEER",
            bg="#0b1220",
            fg="#e2e8f0",
            font=("Segoe UI Semibold", 24),
        ).pack(anchor="w")
        tk.Label(
            frame,
            text="Say “Jarvis” and give one command. Safe supported commands run automatically.",
            bg="#0b1220",
            fg="#94a3b8",
            font=("Segoe UI", 10),
            wraplength=700,
        ).pack(anchor="w", pady=(2, 16))

        status = tk.Frame(frame, bg="#111c2e", padx=16, pady=14, highlightthickness=1, highlightbackground="#24344d")
        status.pack(fill="x")
        self.indicator = tk.Label(
            status,
            text="● MIC OFF",
            bg="#111c2e",
            fg="#94a3b8",
            font=("Segoe UI Semibold", 13),
            width=19,
            anchor="w",
        )
        self.indicator.pack(side="left")
        self.status_text = tk.Label(
            status,
            text="Starting KEER…",
            bg="#111c2e",
            fg="#cbd5e1",
            font=("Segoe UI", 10),
            anchor="w",
        )
        self.status_text.pack(side="left", fill="x", expand=True, padx=(10, 0))

        tk.Label(
            frame,
            text="LATEST TRANSCRIPT",
            bg="#0b1220",
            fg="#64748b",
            font=("Segoe UI Semibold", 9),
        ).pack(anchor="w", pady=(18, 6))
        self.transcript = tk.Label(
            frame,
            text="Waiting for speech…",
            bg="#111c2e",
            fg="#f8fafc",
            font=("Segoe UI", 13),
            justify="left",
            anchor="nw",
            wraplength=680,
            padx=14,
            pady=12,
            height=3,
        )
        self.transcript.pack(fill="x")

        tk.Label(
            frame,
            text="ACTIVITY",
            bg="#0b1220",
            fg="#64748b",
            font=("Segoe UI Semibold", 9),
        ).pack(anchor="w", pady=(16, 6))
        log_frame = tk.Frame(frame, bg="#0b1220")
        log_frame.pack(fill="both", expand=True)
        self.log = tk.Text(
            log_frame,
            height=8,
            bg="#111c2e",
            fg="#cbd5e1",
            insertbackground="#e2e8f0",
            relief="flat",
            wrap="word",
            font=("Consolas", 10),
            padx=12,
            pady=9,
            state="disabled",
        )
        scrollbar = ttk.Scrollbar(log_frame, command=self.log.yview)
        self.log.configure(yscrollcommand=scrollbar.set)
        self.log.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        controls = tk.Frame(frame, bg="#0b1220")
        controls.pack(fill="x", pady=(14, 0))
        self.start_button = ttk.Button(controls, text="Start listening", style="Keer.TButton", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(controls, text="Stop microphone", style="Keer.TButton", command=self.stop)
        self.stop_button.pack(side="left", padx=(10, 0))
        tk.Label(
            controls,
            text="Say “Jarvis stop” to exit voice listening. Audio is not saved.",
            bg="#0b1220",
            fg="#64748b",
            font=("Segoe UI", 9),
        ).pack(side="right")

    def _emit(self, event: str, message: str) -> None:
        self.events.put((event, message))

    def _set_status(self, indicator: str, message: str, color: str) -> None:
        self.indicator.configure(text=indicator, fg=color)
        self.status_text.configure(text=message)

    def _append(self, message: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", message.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _poll(self) -> None:
        while not self.events.empty():
            event, message = self.events.get()
            if event == "starting":
                self._set_status("◌ STARTING", message, "#fbbf24")
                self._append(message)
            elif event == "ready":
                self._append(message)
            elif event == "listening":
                self._set_status("● MIC ON", message, "#fb7185")
            elif event == "processing":
                self._set_status("◌ WORKING", message, "#fbbf24")
            elif event == "transcript":
                self.transcript.configure(text=message)
                self._append(message)
            elif event == "action":
                self._append(f"ACTION DONE: {message}")
            elif event == "response":
                self._append(f"KEER: {message}")
            elif event == "error":
                self._set_status("! CHECK", message, "#f87171")
                self._append(f"ERROR: {message}")
            elif event == "stopped":
                self._set_status("● MIC OFF", message, "#94a3b8")
                self._append(message)
                self.start_button.configure(state="normal")
                self.stop_button.configure(state="disabled")
        if self.root.winfo_exists():
            self.root.after(100, self._poll)

    def start(self) -> None:
        if self.worker is not None and self.worker.is_alive():
            return
        self.assistant = Assistant(
            ollama_model=self.ollama_model,
            ollama_keep_alive=self.ollama_keep_alive,
            on_event=self._emit,
        )
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self._set_status("◌ STARTING", "Loading local models…", "#fbbf24")
        self.worker = threading.Thread(target=self.assistant.run_listen, name="keer-listener", daemon=True)
        self.worker.start()

    def stop(self) -> None:
        if self.assistant is not None:
            self._set_status("◌ STOPPING", "Closing microphone…", "#fbbf24")
            self.stop_button.configure(state="disabled")
            self.assistant.stop()

    def close(self) -> None:
        self.stop()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def run_gui(
    ollama_model: str = PRIMARY_MODEL, ollama_keep_alive: str | int | None = None
) -> None:
    KeerWindow(ollama_model, ollama_keep_alive).run()
