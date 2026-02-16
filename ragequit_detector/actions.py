from __future__ import annotations

import logging
import subprocess
from pathlib import Path


LOGGER = logging.getLogger(__name__)


class RageActions:
    def __init__(self, sound_path: Path) -> None:
        self.sound_path = sound_path

    def notify(self) -> None:
        message = "Bro calm down. It\'s just a bug."
        script = f'display notification "{message}" with title "Rage Quit Detector"'
        try:
            subprocess.run(["osascript", "-e", script], check=False)
        except Exception as exc:
            LOGGER.warning("notification_failed error=%s", exc)

    def play_sound(self) -> None:
        try:
            import simpleaudio  # Imported lazily so app still runs if missing.

            wave = simpleaudio.WaveObject.from_wave_file(str(self.sound_path))
            wave.play()
        except Exception as exc:
            LOGGER.warning("sound_failed error=%s", exc)

    def lock_screen(self) -> None:
        # Try CGSession first, then fallback to the lock-screen keyboard shortcut.
        cg_session = "/System/Library/CoreServices/Menu Extras/User.menu/Contents/Resources/CGSession"
        try:
            result = subprocess.run([cg_session, "-suspend"], check=False)
            if result.returncode == 0:
                return
            LOGGER.warning("cgsession_failed return_code=%s", result.returncode)
        except Exception as exc:
            LOGGER.warning("cgsession_missing_or_failed error=%s", exc)

        # Fallback: emulate Control+Command+Q via AppleScript/System Events.
        try:
            script = (
                'tell application "System Events" '
                'to keystroke "q" using {control down, command down}'
            )
            subprocess.run(["osascript", "-e", script], check=False)
        except Exception as exc:
            LOGGER.warning("lock_fallback_failed error=%s", exc)
