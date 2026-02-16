from __future__ import annotations

import hashlib
import logging
import time
from typing import Callable, Optional

try:
    from pynput import keyboard
except Exception:  # pragma: no cover - covered by runtime behavior, not unit tests.
    keyboard = None  # type: ignore[assignment]


LOGGER = logging.getLogger(__name__)

ANGER_KEYS = set()
if keyboard is not None:
    ANGER_KEYS = {keyboard.Key.backspace, keyboard.Key.delete, keyboard.Key.esc}


class KeyboardMonitor:
    def __init__(self, event_callback: Callable[[float, bool, bool], None]) -> None:
        self._event_callback = event_callback
        self._listener: Optional[keyboard.Listener] = None
        self._last_key_fingerprint: Optional[str] = None
        self.error_message: Optional[str] = None

    def start(self) -> None:
        if self._listener is not None:
            return

        if keyboard is None:
            self.error_message = "pynput is not installed"
            LOGGER.warning("keyboard_monitor_failed error=%s", self.error_message)
            return

        try:
            self._listener = keyboard.Listener(on_press=self._on_press)
            self._listener.start()
            LOGGER.info("keyboard_monitor_started")
        except Exception as exc:
            self.error_message = str(exc)
            LOGGER.warning("keyboard_monitor_failed error=%s", exc)

    def stop(self) -> None:
        if self._listener is None:
            return

        self._listener.stop()
        self._listener = None
        LOGGER.info("keyboard_monitor_stopped")

    def _on_press(self, key: object) -> None:
        now = time.time()
        is_anger = bool(ANGER_KEYS) and key in ANGER_KEYS

        # Keep only anonymized fingerprints for repeat detection; never store typed chars.
        fingerprint = hashlib.blake2s(str(key).encode("utf-8"), digest_size=8).hexdigest()
        is_repeat = self._last_key_fingerprint == fingerprint
        self._last_key_fingerprint = fingerprint

        self._event_callback(now, is_anger, is_repeat)
