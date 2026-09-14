#!/usr/bin/env python3
"""
Marvin Companion App GUI
"""

import os
import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import scrolledtext, ttk

from sesame_companion import (
    AVAILABLE_COMMANDS,
    SesameCompanionApp,
)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    print("[WARNING] python-dotenv not installed. .env file will be ignored.")


class SesameGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Marvin")
        self.root.geometry("1080x720")
        self.root.minsize(900, 620)

        self.robot_ip = os.getenv("SESAME_ROBOT_IP", "192.168.1.1")
        self.sesame_local = False
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")
        # self.tts_engine removed
        self.voice_enabled = tk.BooleanVar(value=True)
        self.wake_word_mode = tk.BooleanVar(
            value=os.getenv("WAKE_WORD_MODE", "false").lower() == "true"
        )
        self.wake_word = os.getenv("WAKE_WORD", "marvin")

        self.is_listening = False
        self.app: SesameCompanionApp | None = None
        self.message_queue = queue.Queue()

        self.bg_color = "#090a0d"
        self.panel_bg = "#101116"
        self.panel_raised = "#1a1d25"
        self.input_bg = "#0b0c10"
        self.border_color = "#222631"
        self.text_color = "#f7f7f8"
        self.muted_text = "#9aa0aa"
        self.dim_text = "#666d7a"
        self.accent_color = "#e8edf7"
        self.accent_soft = "#1b2430"
        self.success_color = "#8ee6bd"
        self.error_color = "#ff6b7a"
        self.user_color = "#a9c7ff"
        self.mono_font = ("SF Mono", 11)
        self.ui_font = ("SF Pro Text", 11)
        self.title_font = ("SF Pro Display", 28, "bold")

        self.setup_ui()
        self.start_backend()
        self.process_queue()

    def setup_ui(self):
        self.root.configure(bg=self.bg_color)
        self.root.option_add("*Font", self.ui_font)
        self.root.option_add("*HighlightThickness", 0)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Root.TFrame", background=self.bg_color)
        style.configure("Panel.TFrame", background=self.panel_bg)
        style.configure("TLabel", background=self.bg_color, foreground=self.text_color)
        style.configure(
            "Panel.TLabel", background=self.panel_bg, foreground=self.text_color
        )
        style.configure(
            "Muted.TLabel", background=self.panel_bg, foreground=self.muted_text
        )
        style.configure(
            "TRadiobutton",
            background=self.panel_bg,
            foreground=self.text_color,
            focuscolor=self.panel_bg,
            borderwidth=0,
        )
        style.map(
            "TRadiobutton",
            background=[("active", self.panel_bg)],
            foreground=[("active", self.text_color)],
        )

        shell = tk.Frame(self.root, bg=self.bg_color)
        shell.pack(fill=tk.BOTH, expand=True, padx=22, pady=22)

        self.create_titlebar(shell)

        body = tk.Frame(shell, bg=self.bg_color)
        body.pack(fill=tk.BOTH, expand=True, pady=(18, 0))
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=0)
        body.rowconfigure(0, weight=1)

        main_panel = self.panel(body)
        main_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        main_panel.rowconfigure(1, weight=1)
        main_panel.columnconfigure(0, weight=1)

        self.create_chat_area(main_panel)
        self.create_input_bar(main_panel)

        side_panel = self.panel(body, width=288)
        side_panel.grid(row=0, column=1, sticky="ns")
        side_panel.grid_propagate(False)
        self.create_side_panel(side_panel)

    def panel(self, parent, width=None):
        frame = tk.Frame(
            parent,
            bg=self.panel_bg,
            bd=1,
            relief=tk.SOLID,
            highlightbackground=self.border_color,
            highlightcolor=self.border_color,
            highlightthickness=1,
            width=width,
        )
        return frame

    def create_titlebar(self, parent):
        bar = tk.Frame(parent, bg=self.bg_color)
        bar.pack(fill=tk.X)

        title = tk.Frame(bar, bg=self.bg_color)
        title.pack(side=tk.LEFT)
        tk.Label(
            title,
            text="MARVIN",
            bg=self.bg_color,
            fg=self.text_color,
            font=self.title_font,
        ).pack(anchor=tk.W)
        tk.Label(
            title,
            text="a quiet command center for your robot",
            bg=self.bg_color,
            fg=self.muted_text,
            font=("SF Mono", 10),
        ).pack(anchor=tk.W, pady=(2, 0))

        status = tk.Frame(bar, bg=self.bg_color)
        status.pack(side=tk.RIGHT)
        self.robot_status_label = tk.Label(
            status,
            text="idle",
            bg=self.bg_color,
            fg=self.muted_text,
            font=("SF Mono", 10),
        )
        self.robot_status_label.pack(side=tk.RIGHT, padx=(12, 0))
        self.connection_label = tk.Label(
            status,
            text="offline",
            bg=self.bg_color,
            fg=self.error_color,
            font=("SF Mono", 10),
        )
        self.connection_label.pack(side=tk.RIGHT)

    def create_chat_area(self, parent):
        header = tk.Frame(parent, bg=self.panel_bg)
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 10))
        header.columnconfigure(0, weight=1)

        ascii_mark = "MARVIN LIVE\nstatus: ready\nmode: companion"
        tk.Label(
            header,
            text=ascii_mark,
            bg=self.panel_bg,
            fg=self.accent_color,
            font=("SF Mono", 10),
            justify=tk.LEFT,
        ).grid(row=0, column=0, sticky="w")

        self.quick_bar = tk.Frame(header, bg=self.panel_bg)
        self.quick_bar.grid(row=0, column=1, sticky="e")
        for label, command in [
            ("wave", "wave"),
            ("dance", "dance"),
            ("bow", "bow"),
            ("rest", "rest"),
            ("stop", "stop"),
        ]:
            self.pill_button(
                self.quick_bar,
                label,
                lambda cmd=command: self.send_quick_command(cmd),
                compact=True,
            ).pack(side=tk.LEFT, padx=(6, 0))

        self.chat_display = scrolledtext.ScrolledText(
            parent,
            wrap=tk.WORD,
            font=self.mono_font,
            bg=self.input_bg,
            fg=self.text_color,
            insertbackground=self.accent_color,
            relief=tk.FLAT,
            padx=18,
            pady=18,
            borderwidth=0,
            selectbackground="#2e3440",
            selectforeground=self.text_color,
        )
        self.chat_display.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 14))
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.tag_config("time", foreground=self.dim_text)
        self.chat_display.tag_config("user", foreground=self.user_color)
        self.chat_display.tag_config("marvin", foreground=self.accent_color)
        self.chat_display.tag_config("system", foreground=self.muted_text)
        self.chat_display.tag_config("error", foreground=self.error_color)
        self.chat_display.tag_config("success", foreground=self.success_color)

    def create_input_bar(self, parent):
        input_shell = tk.Frame(parent, bg=self.panel_bg)
        input_shell.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 18))
        input_shell.columnconfigure(0, weight=1)

        self.input_entry = tk.Entry(
            input_shell,
            font=("SF Mono", 12),
            bg=self.input_bg,
            fg=self.text_color,
            insertbackground=self.accent_color,
            relief=tk.FLAT,
            bd=0,
        )
        self.input_entry.grid(row=0, column=0, sticky="ew", ipady=13, padx=(0, 10))
        self.input_entry.insert(0, "ask marvin to wave, dance, or speak")
        self.input_entry.bind("<FocusIn>", self.clear_placeholder)
        self.input_entry.bind("<Return>", lambda e: self.send_message())

        self.mic_button = self.pill_button(input_shell, "mic", self.toggle_listening)
        self.mic_button.grid(row=0, column=1, padx=(0, 8))
        self.send_button = self.pill_button(input_shell, "send", self.send_message, primary=True)
        self.send_button.grid(row=0, column=2)

    def create_side_panel(self, parent):
        content = tk.Frame(parent, bg=self.panel_bg)
        content.pack(fill=tk.BOTH, expand=True, padx=18, pady=18)

        tk.Label(
            content,
            text="control",
            bg=self.panel_bg,
            fg=self.text_color,
            font=("SF Pro Display", 17, "bold"),
        ).pack(anchor=tk.W)
        tk.Label(
            content,
            text="robot state, voice, and motion",
            bg=self.panel_bg,
            fg=self.muted_text,
            font=("SF Mono", 9),
        ).pack(anchor=tk.W, pady=(2, 18))

        self.create_toggle(content, "voice mode", self.voice_enabled, self.toggle_voice_mode)
        self.create_toggle(
            content,
            f"wake word: {self.wake_word}",
            self.wake_word_mode,
            self.toggle_wake_word_mode,
        )

        # TTS radio buttons removed

        self.section_label(content, "robot")
        info = tk.Frame(content, bg=self.input_bg, padx=12, pady=12)
        info.pack(fill=tk.X, pady=(0, 16))
        self.ip_label = self.info_row(info, "ip", self.robot_ip, 0)
        self.face_label = self.info_row(info, "face", "unknown", 1)
        self.command_label = self.info_row(info, "cmd", "none", 2)

        self.pill_button(content, "refresh status", self.refresh_status).pack(fill=tk.X)

        self.section_label(content, "commands")
        commands = tk.Text(
            content,
            height=9,
            wrap=tk.WORD,
            font=("SF Mono", 9),
            bg=self.input_bg,
            fg=self.muted_text,
            relief=tk.FLAT,
            padx=12,
            pady=12,
            borderwidth=0,
        )
        commands.pack(fill=tk.BOTH, expand=True)
        commands.insert(tk.END, "  ".join(AVAILABLE_COMMANDS))
        commands.config(state=tk.DISABLED)

    def create_toggle(self, parent, text, variable, command):
        button = tk.Checkbutton(
            parent,
            text=text,
            variable=variable,
            command=command,
            bg=self.panel_bg,
            fg=self.text_color,
            selectcolor=self.input_bg,
            activebackground=self.panel_bg,
            activeforeground=self.text_color,
            font=("SF Mono", 10),
            relief=tk.FLAT,
            anchor=tk.W,
            padx=0,
            pady=6,
        )
        button.pack(fill=tk.X)

    def section_label(self, parent, text):
        tk.Label(
            parent,
            text=text.upper(),
            bg=self.panel_bg,
            fg=self.dim_text,
            font=("SF Mono", 9, "bold"),
        ).pack(anchor=tk.W, pady=(18, 8))

    def info_row(self, parent, label, value, row):
        tk.Label(
            parent,
            text=label,
            bg=self.input_bg,
            fg=self.dim_text,
            font=("SF Mono", 9),
        ).grid(row=row, column=0, sticky=tk.W, pady=3)
        value_label = tk.Label(
            parent,
            text=value,
            bg=self.input_bg,
            fg=self.text_color,
            font=("SF Mono", 9),
        )
        value_label.grid(row=row, column=1, sticky=tk.E, pady=3, padx=(12, 0))
        parent.columnconfigure(1, weight=1)
        return value_label

    def pill_button(self, parent, text, command, primary=False, compact=False):
        bg = self.accent_color if primary else self.panel_raised
        fg = self.bg_color if primary else self.text_color
        hover_bg = "#ffffff" if primary else "#242936"
        padx = 14 if compact else 18
        pady = 7 if compact else 12

        button = tk.Label(
            parent,
            text=text,
            bg=bg,
            fg=fg,
            font=("SF Mono", 10, "bold" if primary else "normal"),
            padx=padx,
            pady=pady,
            cursor="hand2",
        )
        button.default_bg = bg
        button.default_fg = fg
        button.hover_bg = hover_bg
        button.bind("<Button-1>", lambda _event: command())
        button.bind("<Enter>", lambda _event: button.config(bg=button.hover_bg))
        button.bind("<Leave>", lambda _event: button.config(bg=button.default_bg))
        return button

    def clear_placeholder(self, _event):
        if self.input_entry.get() == "ask marvin to wave, dance, or speak":
            self.input_entry.delete(0, tk.END)

    def start_backend(self):
        # Snapshot Tk variables here on the main thread: Tcl/Tk is
        # single-threaded, so .get() from the worker below would raise
        # "RuntimeError: main thread is not in main loop" and the backend
        # would never initialize (every button then reports "not ready").
        voice_enabled = self.voice_enabled.get()
        wake_word_mode = self.wake_word_mode.get()

        def init_app():
            try:
                self.app = SesameCompanionApp(
                    self.robot_ip,
                    self.sesame_local,
                    self.gemini_api_key,
                    voice_enabled,
                    self.wake_word,
                    wake_word_mode,
                )
                self.message_queue.put(("system", "backend initialized"))
                self.check_connection()
            except Exception as e:
                self.message_queue.put(("error", f"failed to initialize: {e}"))

        threading.Thread(target=init_app, daemon=True).start()

    def check_connection(self):
        if not self.app:
            return

        def check():
            try:
                status = self.app.robot.get_status()
                if "error" in status:
                    self.message_queue.put(("connection", False))
                else:
                    self.message_queue.put(("connection", True))
                    self.message_queue.put(("status", status))
            except Exception:
                self.message_queue.put(("connection", False))

        threading.Thread(target=check, daemon=True).start()

    def send_message(self):
        message = self.input_entry.get().strip()
        if not message or message == "ask marvin to wave, dance, or speak":
            return

        self.input_entry.delete(0, tk.END)
        self.add_message("user", message)

        # Snapshot on the main thread (see start_backend): the worker below
        # must not touch Tk variables.
        voice_on = self.voice_enabled.get()

        def process():
            try:
                if not self.app:
                    self.message_queue.put(("error", "backend is not ready yet"))
                    return
                response, interpretation = self.app.process_input(message)
                self.message_queue.put(("marvin", interpretation.get("response", response)))

                if voice_on and "response" in interpretation:
                    face = (
                        interpretation.get("face")
                        if not interpretation.get("command")
                        else None
                    )
                    self.app.voice.speak(
                        interpretation["response"],
                        async_mode=True,
                        face=face,
                        robot_controller=self.app.robot,
                    )
            except Exception as e:
                self.message_queue.put(("error", f"error: {e}"))

        threading.Thread(target=process, daemon=True).start()

    def toggle_listening(self):
        if not self.voice_enabled.get():
            self.add_message("system", "voice mode is disabled")
            return

        if self.wake_word_mode.get():
            self.add_message("system", f"say '{self.wake_word}' to trigger listening")
            return

        if self.is_listening:
            return

        self.is_listening = True
        self.mic_button.default_bg = self.error_color
        self.mic_button.config(bg=self.error_color, text="stop")
        self.add_message("system", "listening...")

        def listen():
            try:
                if not self.app:
                    self.message_queue.put(("error", "backend is not ready yet"))
                    return
                text = self.app.voice.listen()
                if text:
                    self.message_queue.put(("voice_input", text))
                else:
                    self.message_queue.put(("system", "no speech detected"))
            except Exception as e:
                self.message_queue.put(("error", f"voice error: {e}"))
            finally:
                self.message_queue.put(("listening_done", None))

        threading.Thread(target=listen, daemon=True).start()

    def send_quick_command(self, command):
        self.add_message("system", f"run {command}")

        def execute():
            try:
                if not self.app:
                    self.message_queue.put(("error", "backend is not ready yet"))
                    return
                result = self.app.robot.send_command(command)
                if "error" in result:
                    self.message_queue.put(("error", f"command failed: {result['error']}"))
                else:
                    self.message_queue.put(("success", f"{command} executed"))
                    self.refresh_status()
            except Exception as e:
                self.message_queue.put(("error", f"error: {e}"))

        threading.Thread(target=execute, daemon=True).start()

    def refresh_status(self):
        self.check_connection()

    def toggle_voice_mode(self):
        if self.app:
            self.app.voice_mode = self.voice_enabled.get()
            self.app.voice.voice_enabled = self.voice_enabled.get()
        status = "enabled" if self.voice_enabled.get() else "disabled"
        self.add_message("system", f"voice mode {status}")

    def toggle_wake_word_mode(self):
        if self.app:
            self.app.wake_word_mode = self.wake_word_mode.get()
        status = "enabled" if self.wake_word_mode.get() else "disabled"
        self.add_message("system", f"wake word mode {status}")

        if self.wake_word_mode.get():
            self.start_wake_word_listener()

    # TTS toggle method removed

    def start_wake_word_listener(self):
        def listen_loop():
            # NOTE: must not call Tk Variable .get() here — this runs on a
            # worker thread and Tcl is main-thread-only. The plain-bool
            # mirrors on the backend are kept in sync by the toggle
            # handlers, so read those instead.
            while (
                self.app
                and self.app.wake_word_mode
                and self.app.voice.voice_enabled
            ):
                try:
                    if not self.app:
                        continue
                    if self.app.voice.listen_for_wake_word(timeout=10):
                        self.message_queue.put(("system", "wake word detected"))
                        text = self.app.voice.listen(timeout=10)
                        if text:
                            self.message_queue.put(("voice_input", text))
                        else:
                            self.message_queue.put(("system", "no command received"))
                except Exception as e:
                    self.message_queue.put(("error", f"wake word error: {e}"))
                    break

        threading.Thread(target=listen_loop, daemon=True).start()

    def add_message(self, sender, message):
        self.chat_display.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%H:%M")

        if sender == "user":
            self.chat_display.insert(tk.END, f"{timestamp}  ", "time")
            self.chat_display.insert(tk.END, "you     ", "user")
            self.chat_display.insert(tk.END, f"{message}\n")
        elif sender == "marvin":
            self.chat_display.insert(tk.END, f"{timestamp}  ", "time")
            self.chat_display.insert(tk.END, "marvin  ", "marvin")
            self.chat_display.insert(tk.END, f"{message}\n")
        elif sender == "system":
            self.chat_display.insert(tk.END, f"{timestamp}  ", "time")
            self.chat_display.insert(tk.END, f"system  {message}\n", "system")
        elif sender == "error":
            self.chat_display.insert(tk.END, f"{timestamp}  ", "time")
            self.chat_display.insert(tk.END, f"error   {message}\n", "error")
        elif sender == "success":
            self.chat_display.insert(tk.END, f"{timestamp}  ", "time")
            self.chat_display.insert(tk.END, f"ok      {message}\n", "success")

        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)

    def process_queue(self):
        try:
            while True:
                msg_type, data = self.message_queue.get_nowait()

                if msg_type in ["user", "marvin", "system", "error", "success"]:
                    self.add_message(msg_type, data)
                elif msg_type == "connection":
                    if data:
                        self.connection_label.config(text="online", fg=self.success_color)
                    else:
                        self.connection_label.config(text="offline", fg=self.error_color)
                elif msg_type == "status":
                    self.face_label.config(text=data.get("currentFace", "unknown"))
                    self.command_label.config(text=data.get("currentCommand", "none") or "none")
                    self.robot_status_label.config(
                        text=data.get("currentCommand", "idle") or "idle"
                    )
                elif msg_type == "voice_input":
                    self.add_message("user", f"[voice] {data}")
                    self.input_entry.delete(0, tk.END)
                    self.input_entry.insert(0, data)
                    self.send_message()
                elif msg_type == "listening_done":
                    self.is_listening = False
                    self.mic_button.default_bg = self.panel_raised
                    self.mic_button.config(bg=self.panel_raised, text="mic")

        except queue.Empty:
            pass

        self.root.after(100, self.process_queue)


def main():
    root = tk.Tk()
    SesameGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
