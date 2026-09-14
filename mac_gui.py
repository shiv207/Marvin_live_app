#!/usr/bin/env python3
"""Native-feeling macOS GUI for Marvin, built on pywebview.

This is a presentation layer only. Every action here is a thin wrapper
around `SesameCompanionApp` from sesame_companion.py - the exact same
backend/agent/API/config layer that sesame_companion.py (CLI mode) and
sesame_gui.py (Tkinter mode) already drive. No business logic, API
calls, or robot/voice/AI handling is duplicated here.
"""

import json
import os
import sys
import threading
from pathlib import Path
from typing import Any, Dict, Optional

import webview

from sesame_companion import (
    AVAILABLE_COMMANDS,
    AVAILABLE_FACES,
    SesameCompanionApp,
)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    print("[WARNING] python-dotenv not installed. .env file will be ignored.")

ASSETS_DIR = Path(__file__).resolve().parent / "mac_gui_assets"
INDEX_HTML = ASSETS_DIR / "index.html"


class MarvinBridge:
    """JS-callable API exposed to the page as `window.pywebview.api`.

    pywebview runs each exposed method call on its own worker thread, so
    blocking backend calls (Gemini, robot HTTP, mic listening) never
    freeze the window - mirroring the thread/queue pattern sesame_gui.py
    uses, without needing to manage the threads by hand here.
    """

    def __init__(self) -> None:
        self.window: Optional[webview.Window] = None
        self.app: Optional[SesameCompanionApp] = None
        self.init_error: Optional[str] = None
        self._wake_word_generation = 0

    def init_backend(self) -> None:
        robot_ip = os.getenv("SESAME_ROBOT_IP", "mock")
        gemini_api_key = os.getenv("GEMINI_API_KEY", "")
        voice_enabled = os.getenv("VOICE_ENABLED", "true").lower() == "true"
        wake_word = os.getenv("WAKE_WORD", "hey sesame")
        wake_word_mode = os.getenv("WAKE_WORD_MODE", "false").lower() == "true"

        if not gemini_api_key:
            self.init_error = (
                "GEMINI_API_KEY is not set. Add it to your .env file and relaunch."
            )
            return

        try:
            self.app = SesameCompanionApp(
                robot_ip,
                False,
                gemini_api_key,
                voice_enabled,
                wake_word,
                wake_word_mode,
            )
        except Exception as e:  # noqa: BLE001 - surfaced to the UI, not swallowed
            self.init_error = str(e)

    def _emit(self, js: str) -> None:
        if self.window is not None:
            try:
                self.window.evaluate_js(js)
            except Exception:
                pass

    # ---- called from JS via window.pywebview.api.* ----

    def get_init_state(self) -> Dict[str, Any]:
        return {
            "ready": self.app is not None,
            "error": self.init_error,
            "robot_ip": self.app.robot.robot_ip if self.app else os.getenv("SESAME_ROBOT_IP", "mock"),
            "wake_word": self.app.voice.wake_word if self.app else os.getenv("WAKE_WORD", "hey sesame"),
            "voice_enabled": self.app.voice_mode if self.app else True,
            "wake_word_mode": self.app.wake_word_mode if self.app else False,
            "commands": AVAILABLE_COMMANDS,
            "faces": AVAILABLE_FACES,
        }

    def get_status(self) -> Dict[str, Any]:
        if not self.app:
            return {"error": "backend not ready"}
        return self.app.robot.get_status()

    def send_message(self, text: str) -> Dict[str, Any]:
        if not self.app:
            return {"error": "backend not ready"}
        text = (text or "").strip()
        if not text:
            return {"error": "empty message"}
        try:
            response, interpretation = self.app.process_input(text)
            if self.app.voice_mode and "response" in interpretation:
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
            return {"response": response, "interpretation": interpretation}
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)}

    def send_command(self, command: str) -> Dict[str, Any]:
        if not self.app:
            return {"error": "backend not ready"}
        return self.app.robot.send_command(command)

    def listen(self) -> Dict[str, Any]:
        if not self.app:
            return {"error": "backend not ready"}
        text = self.app.voice.listen()
        return {"text": text}

    def set_voice_enabled(self, enabled: bool) -> Dict[str, Any]:
        if self.app:
            self.app.voice_mode = bool(enabled)
            self.app.voice.voice_enabled = bool(enabled)
        return {"voice_enabled": bool(enabled)}

    def set_wake_word_mode(self, enabled: bool) -> Dict[str, Any]:
        enabled = bool(enabled)
        if self.app:
            self.app.wake_word_mode = enabled
        if enabled:
            self._start_wake_word_listener()
        else:
            # Invalidate any in-flight listener loop. It may still be blocked
            # inside a up-to-10s listen_for_wake_word() call, but it will see
            # the generation mismatch and exit on its next check.
            self._wake_word_generation += 1
        return {"wake_word_mode": enabled}

    def _start_wake_word_listener(self) -> None:
        # Always spawn a fresh listener rather than gating on whether a
        # previous thread is still alive: that thread may be blocked inside
        # a blocking listen call for up to 10s, and skipping the new start
        # in that window would silently strand wake-word mode with nothing
        # listening. A stale thread from a prior generation exits on its own
        # once its blocking call returns.
        self._wake_word_generation += 1
        generation = self._wake_word_generation

        def loop() -> None:
            while (
                generation == self._wake_word_generation
                and self.app
                and self.app.wake_word_mode
            ):
                try:
                    if self.app.voice.listen_for_wake_word(timeout=10):
                        self._emit("window.marvin && window.marvin.onWakeWord()")
                        text = self.app.voice.listen(timeout=10)
                        if text:
                            self._emit(
                                f"window.marvin && window.marvin.onVoiceCommand({json.dumps(text)})"
                            )
                except Exception as e:  # noqa: BLE001
                    self._emit(
                        f"window.marvin && window.marvin.onError({json.dumps(str(e))})"
                    )
                    break

        threading.Thread(target=loop, daemon=True).start()


def main() -> None:
    bridge = MarvinBridge()
    bridge.init_backend()

    window = webview.create_window(
        "Marvin",
        url=str(INDEX_HTML),
        js_api=bridge,
        width=1180,
        height=780,
        min_size=(960, 640),
        # The app commits to a fixed light Aqua/chrome identity rather than
        # following the system appearance (see index.html's :root comment):
        # vibrancy would tint the native title bar dark under system dark
        # mode, clashing with the light content below it. An opaque window
        # keeps the title bar consistent with the pearl canvas underneath.
        background_color="#EEF1F4",
        transparent=False,
        vibrancy=False,
        text_select=True,
        confirm_close=False,
    )
    bridge.window = window
    window.events.shown += _force_light_appearance
    webview.start(debug=False)


def _force_light_appearance() -> None:
    """Pin the native title bar to Aqua regardless of system appearance.

    pywebview's `vibrancy`/`transparent` window flags only affect the
    WebKit content view - the native NSWindow title bar follows the
    system-wide light/dark setting independently. Since this app commits
    to a fixed light identity (Aqua predates dark mode; see index.html),
    a dark-mode user would otherwise see a black title bar clash against
    the light pearl content below it.

    pywebview fires window events (including `shown`) from a worker
    thread, but AppKit view/window mutations are main-thread-only -
    calling setAppearance_ directly here crashes with "Must only be used
    from the main thread" (SIGTRAP). Hop to the main thread the standard
    PyObjC way: an NSObject whose selector is invoked via
    performSelectorOnMainThread_withObject_waitUntilDone_.
    """
    if sys.platform != "darwin":
        return
    try:
        import AppKit

        class _AppearanceApplier(AppKit.NSObject):
            def apply_(self, _arg):
                aqua = AppKit.NSAppearance.appearanceNamed_(AppKit.NSAppearanceNameAqua)
                for w in AppKit.NSApplication.sharedApplication().windows():
                    w.setAppearance_(aqua)

        applier = _AppearanceApplier.alloc().init()
        applier.performSelectorOnMainThread_withObject_waitUntilDone_("apply:", None, False)
    except Exception:
        pass


if __name__ == "__main__":
    main()
