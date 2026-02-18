from __future__ import annotations

import logging
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import rumps

from .actions import RageActions
from .config import AppConfig, ConfigManager
from .detector import CHECK_INTERVAL_SECONDS, COOLDOWN_SECONDS, SENSITIVITY_THRESHOLDS, RageDetector
from .keyboard import KeyboardMonitor


LOGGER = logging.getLogger(__name__)


def has_accessibility_permission() -> Optional[bool]:
    try:
        from ApplicationServices import AXIsProcessTrusted

        return bool(AXIsProcessTrusted())
    except Exception:
        pass

    try:
        from Quartz import AXIsProcessTrusted

        return bool(AXIsProcessTrusted())
    except Exception:
        pass

    try:
        from Quartz.CoreGraphics import AXIsProcessTrusted

        return bool(AXIsProcessTrusted())
    except Exception:
        return None


class RageQuitMenuBarApp(rumps.App):
    def __init__(
        self,
        config_manager: ConfigManager,
        sound_path: Path,
        icon_path: Optional[Path] = None,
        assets_dir: Optional[Path] = None,
    ) -> None:
        super().__init__("", quit_button=None)
        self.config_manager = config_manager
        self.config: AppConfig = self.config_manager.load()
        self.detector = RageDetector()
        self.actions = RageActions(sound_path=sound_path)
        self.keyboard = KeyboardMonitor(event_callback=self.detector.record_key_event)
        self.last_trigger_time: Optional[datetime] = None
        self.permission_ok: Optional[bool] = None
        self._icon_path = icon_path
        self._assets_dir = assets_dir or sound_path.parent
        self._cooldown_start_epoch: Optional[float] = None

        self._build_menu()
        self._sync_menu_from_config()

        if self._icon_path and self._icon_path.exists():
            self.icon = str(self._icon_path)
            self.template = True

        self.keyboard.start()
        self.permission_ok = has_accessibility_permission()

        self.timer = rumps.Timer(self._on_tick, CHECK_INTERVAL_SECONDS)
        self.timer.start()

        self.permissions_timer = rumps.Timer(self._refresh_permission_status, 5.0)
        self.permissions_timer.start()

    def _build_menu(self) -> None:
        self.enable_item = rumps.MenuItem("Enable detector", callback=self._toggle_enabled)

        sensitivity_menu = rumps.MenuItem("Sensitivity")
        self.sensitivity_items = {
            "low": rumps.MenuItem("Low", callback=self._set_sensitivity),
            "med": rumps.MenuItem("Med", callback=self._set_sensitivity),
            "high": rumps.MenuItem("High", callback=self._set_sensitivity),
        }
        for item in self.sensitivity_items.values():
            sensitivity_menu.add(item)

        lock_mode_menu = rumps.MenuItem("Lock mode")
        self.lock_mode_items = {
            "off": rumps.MenuItem("Off", callback=self._set_lock_mode),
            "on": rumps.MenuItem("On", callback=self._set_lock_mode),
        }
        for item in self.lock_mode_items.values():
            lock_mode_menu.add(item)

        self.sound_item = rumps.MenuItem("Play sound on rage", callback=self._toggle_sound)
        self.stop_sound_item = rumps.MenuItem("Stop sound", callback=self._stop_sound)
        sound_file_menu = rumps.MenuItem("Rage sound")
        self.sound_file_items: dict[str, rumps.MenuItem] = {}
        for p in sorted(self._assets_dir.glob("*.wav")) + sorted(self._assets_dir.glob("*.mp3")):
            item = rumps.MenuItem(p.name, callback=self._set_sound_file)
            self.sound_file_items[p.name] = item
            sound_file_menu.add(item)
        if not self.sound_file_items:
            placeholder = rumps.MenuItem("(no .wav/.mp3 in assets)", callback=None)
            placeholder.set_callback(None)
            sound_file_menu.add(placeholder)

        self.test_item = rumps.MenuItem("Test trigger", callback=self._test_trigger)

        self.score_item = rumps.MenuItem("Last rage score: 0.00")
        self.score_item.set_callback(None)

        self.cooldown_item = rumps.MenuItem("Cooldown: Ready")
        self.cooldown_item.set_callback(None)

        self.last_trigger_item = rumps.MenuItem("Last trigger: Never")
        self.last_trigger_item.set_callback(None)

        self.permission_item = rumps.MenuItem("Accessibility: Checking...")
        self.permission_item.set_callback(None)

        self.help_item = rumps.MenuItem("How to enable Accessibility", callback=self._show_accessibility_help)
        self.quit_item = rumps.MenuItem("Quit", callback=self._quit)

        self.menu = [
            self.enable_item,
            sensitivity_menu,
            lock_mode_menu,
            self.sound_item,
            self.stop_sound_item,
            sound_file_menu,
            None,
            self.test_item,
            None,
            self.score_item,
            self.cooldown_item,
            self.last_trigger_item,
            self.permission_item,
            self.help_item,
            None,
            self.quit_item,
        ]

    def _sync_menu_from_config(self) -> None:
        self.enable_item.state = int(self.config.enabled)
        for key, item in self.lock_mode_items.items():
            item.state = int(self.config.lock_mode == key)
        self.sound_item.state = int(self.config.play_sound_on_rage)
        for key, item in self.sensitivity_items.items():
            item.state = int(self.config.sensitivity == key)
        for name, item in self.sound_file_items.items():
            item.state = int(self.config.sound_file == name)

    def _save_config(self) -> None:
        self.config_manager.save(self.config)

    def _toggle_enabled(self, _: rumps.MenuItem) -> None:
        self.config.enabled = not self.config.enabled
        self.enable_item.state = int(self.config.enabled)
        self._save_config()

    def _set_lock_mode(self, sender: rumps.MenuItem) -> None:
        label = sender.title.lower()
        self.config.lock_mode = "on" if label == "on" else "off"
        self._sync_menu_from_config()
        self._save_config()

    def _toggle_sound(self, _: rumps.MenuItem) -> None:
        self.config.play_sound_on_rage = not self.config.play_sound_on_rage
        self.sound_item.state = int(self.config.play_sound_on_rage)
        self._save_config()

    def _stop_sound(self, _: rumps.MenuItem) -> None:
        self.actions.stop_sound()

    def _set_sound_file(self, sender: rumps.MenuItem) -> None:
        name = sender.title
        if name not in self.sound_file_items:
            return
        self.config.sound_file = name
        self.actions.sound_path = self._assets_dir / name
        self._sync_menu_from_config()
        self._save_config()

    def _set_sensitivity(self, sender: rumps.MenuItem) -> None:
        label = sender.title.lower()
        self.config.sensitivity = "med" if label == "med" else label  # type: ignore[assignment]
        self._sync_menu_from_config()
        self._save_config()

    def _show_accessibility_help(self, _: rumps.MenuItem) -> None:
        rumps.alert(
            title="Accessibility Permission",
            message=(
                "Open System Settings > Privacy & Security > Accessibility, "
                "then enable this app or your terminal/Python runtime."
            ),
        )
        try:
            subprocess.run(
                [
                    "open",
                    "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility",
                ],
                check=False,
            )
        except Exception as exc:
            LOGGER.warning("open_settings_failed error=%s", exc)

    def _trigger_actions(self, is_test_trigger: bool = False) -> None:
        self.actions.notify()
        if self.config.play_sound_on_rage:
            self.actions.play_sound()
        if self.config.lock_mode == "on":
            self.actions.lock_screen()

    def _test_trigger(self, _: rumps.MenuItem) -> None:
        self._trigger_actions(is_test_trigger=True)
        self.last_trigger_time = datetime.now()
        self._cooldown_start_epoch = time.time()
        self._refresh_status_labels()

    def _refresh_status_labels(self) -> None:
        self.score_item.title = f"Last rage score: {self.detector.last_score:.2f}"

        # Cooldown timer
        if self._cooldown_start_epoch is not None:
            elapsed = time.time() - self._cooldown_start_epoch
            remaining = COOLDOWN_SECONDS - elapsed
            if remaining > 0:
                self.cooldown_item.title = f"Cooldown: {int(remaining)}s remaining"
                self.title = f"{int(remaining)}s"
            else:
                self.cooldown_item.title = "Cooldown: Ready"
                self.title = ""
        else:
            self.cooldown_item.title = "Cooldown: Ready"
            self.title = ""

        if self.last_trigger_time is None:
            self.last_trigger_item.title = "Last trigger: Never"
        else:
            self.last_trigger_item.title = f"Last trigger: {self.last_trigger_time.strftime('%Y-%m-%d %H:%M:%S')}"

        if self.keyboard.error_message:
            self.permission_item.title = f"Keyboard hook unavailable: {self.keyboard.error_message}"
            return

        if self.permission_ok is True:
            self.permission_item.title = "Accessibility: OK"
        elif self.permission_ok is False:
            self.permission_item.title = "Accessibility: Missing"
        else:
            self.permission_item.title = "Accessibility: Unknown"

    def _refresh_permission_status(self, _: rumps.Timer) -> None:
        self.permission_ok = has_accessibility_permission()
        if self.permission_ok is False and self.keyboard.error_message:
            LOGGER.warning("keyboard_permission_issue error=%s", self.keyboard.error_message)
        self._refresh_status_labels()

    def _on_tick(self, _: rumps.Timer) -> None:
        if not self.config.enabled:
            return

        threshold = SENSITIVITY_THRESHOLDS[self.config.sensitivity]
        state = self.detector.check_trigger(now=time.time(), threshold=threshold)

        if state.should_trigger:
            LOGGER.info("rage_triggered score=%.3f sensitivity=%s", state.rage_score, self.config.sensitivity)
            self.last_trigger_time = state.triggered_at
            self._cooldown_start_epoch = time.time()
            self._trigger_actions()

        self._refresh_status_labels()

    def _quit(self, _: rumps.MenuItem) -> None:
        self.keyboard.stop()
        rumps.quit_application()
