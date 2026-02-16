from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

LOGGER = logging.getLogger(__name__)

_NOTIFICATION_TITLE = "Rage Quit Detector"
_NOTIFICATION_MESSAGE = "Calm down bro! You're typing like production just went down."


def _notify_native() -> bool:
    """Use Foundation NSUserNotification (must be called from main thread). Works when app is properly signed/bundled."""
    try:
        from Foundation import NSUserNotification, NSUserNotificationCenter

        notification = NSUserNotification.alloc().init()
        notification.setTitle_(_NOTIFICATION_TITLE)
        notification.setInformativeText_(_NOTIFICATION_MESSAGE)
        center = NSUserNotificationCenter.defaultUserNotificationCenter()
        center.deliverNotification_(notification)
        return True
    except Exception:
        return False


def _notify_osascript() -> bool:
    """Fallback: osascript display notification. Works from menu bar / Terminal."""
    message = _NOTIFICATION_MESSAGE
    escaped = message.replace("\\", "\\\\").replace('"', '\\"')
    script = f'display notification "{escaped}" with title "{_NOTIFICATION_TITLE}"'
    try:
        subprocess.Popen(
            ["/usr/bin/osascript", "-e", script],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True  # assume success; don't block run loop by waiting
    except Exception:
        return False


class RageActions:
    def __init__(self, sound_path: Path) -> None:
        self.sound_path = sound_path

    def notify(self) -> None:
        if _notify_native():
            return
        if _notify_osascript():
            return
        LOGGER.warning("notification_failed both native and osascript failed")

    def _play_sound_afplay(self) -> bool:
        """Play WAV via macOS afplay (subprocess). Avoids in-process C extensions that can segfault with PyObjC/rumps."""
        if sys.platform != "darwin":
            return False
        if not self.sound_path.exists():
            return False
        try:
            subprocess.Popen(
                ["afplay", str(self.sound_path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return True
        except Exception as exc:
            LOGGER.debug("afplay_failed error=%s", exc)
            return False

    def play_sound(self) -> None:
        if self._play_sound_afplay():
            return
        try:
            import simpleaudio  # Imported lazily so app still runs if missing.

            wave = simpleaudio.WaveObject.from_wave_file(str(self.sound_path))
            wave.play()
        except Exception as exc:
            LOGGER.warning("sound_failed error=%s", exc)

    def _lock_via_applescript(self) -> bool:
        """Lock screen via Ctrl+Cmd+Q. Works on macOS Big Sur and later (CGSession was removed)."""
        script = 'tell application "System Events" to key code 12 using {control down, command down}'
        try:
            result = subprocess.run(
                ["/usr/bin/osascript", "-e", script],
                capture_output=True,
                timeout=5,
                check=False,
            )
            if result.returncode == 0:
                return True
            LOGGER.warning("lock_applescript_failed return_code=%s stderr=%s", result.returncode, result.stderr)
        except Exception as exc:
            LOGGER.warning("lock_applescript_failed error=%s", exc)
        return False

    def _lock_with_cgsession(self) -> bool:
        """Legacy: CGSession -suspend. Only used on older macOS where the binary still exists."""
        cg_session = Path("/System/Library/CoreServices/Menu Extras/User.menu/Contents/Resources/CGSession")
        if not cg_session.exists():
            return False
        try:
            result = subprocess.run([str(cg_session), "-suspend"], check=False, timeout=5)
            if result.returncode == 0:
                return True
            LOGGER.warning("cgsession_failed return_code=%s", result.returncode)
        except Exception as exc:
            LOGGER.warning("cgsession_failed error=%s", exc)
        return False

    def lock_screen(self) -> None:
        if self._lock_with_cgsession():
            return
        if self._lock_via_applescript():
            return
        LOGGER.warning("lock_screen_failed no method succeeded")
