# Privacy and security

This document describes how Rage-quit Keyboard Detector handles your data and what permissions it uses.

## No keylogging

The app does **not** store or log typed characters. It only keeps in-memory event metadata for the last 5 seconds:

- **Timestamp** — when each key event occurred (for computing speed and burst metrics)
- **Anger-key category** — whether the key was backspace, delete, or escape vs. other keys (used in the rage formula)
- **Anonymized repeat fingerprint** — a flag indicating consecutive repeat key presses, not the actual key identity

Older events are dropped; nothing is written to disk except your preferences (see Config below).

## No network

The app does not connect to the internet. All processing is local.

## Subprocess calls

Notifications, sound, and lock screen use fixed scripts and paths:

- **Notifications**: `/usr/bin/osascript` with a single `display notification` command, or Foundation `NSUserNotification` when available. No `shell=True`; arguments are passed as a list.
- **Sound**: `afplay` (macOS built-in) or the `simpleaudio` library, with a fixed path to `assets/calm.wav`.
- **Lock**: `/usr/bin/osascript` running a single AppleScript line, or (on older macOS) the system `CGSession -suspend` binary.

All subprocess arguments are list-based to avoid shell injection. No user or external input is passed into these commands.

## Config and local files

Stored under `~/Library/Application Support/RageQuitDetector/`:

- **config.json** — Your preferences only: boolean and enum-style options (e.g. enabled, sensitivity, lock mode, play sound on rage). All values are validated with Pydantic; no free-form text or secrets are stored.
- **menu_icon.png** — A small generated menu bar icon created on first run (no user content).

## Permissions

- **Global keyboard monitoring** requires **Accessibility** access (System Settings → Privacy & Security → Accessibility). This is required to observe key events; the app does not request elevated or admin privileges.
- **Lock screen** uses System Events via AppleScript (same Accessibility context). On older macOS, it may use the system `CGSession` binary when available.

No other special permissions are required. Notifications use the standard macOS notification permission for the host app (Terminal, PyCharm, or the packaged app).
