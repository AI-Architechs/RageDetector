# Rage-quit Keyboard Detector (macOS)

A small menu bar app that detects rage typing from global keyboard patterns and nudges you to calm down.

## Requirements

- **macOS** (uses Accessibility, Quartz, and optionally `afplay` for sound).
- **Python 3.10, 3.11, or 3.12** (recommended; tested with 3.10+). Older 3.x may work but are not recommended.
- Virtual environment recommended (e.g. `python3 -m venv .venv`).

See [Privacy and security](PRIVACY_AND_SECURITY.md) for how the app handles data and permissions.

## Privacy

100% local. No keystrokes are stored or sent anywhere. The detector only analyzes timing patterns in memory and discards them immediately. No text, no content, no network calls.

## Features

- Menu bar app (`rumps`) with:
  - Icon-only menu bar item (no text label)
  - Enable detector toggle
  - Sensitivity (`Low`, `Med`, `High`)
  - Lock mode (`Off` / `On`) — when On, lock screen on both rage and test trigger
  - Sound-on-rage toggle and **configurable rage sound**: choose any `.wav` or `.mp3` in `assets/` (default: `calm_music.mp3` — 30s music; or `calm_notification.wav` — short beep)
  - Test trigger action
  - **Visual cooldown timer**: after a trigger, a live countdown appears in the menu bar (e.g. `30s`, `29s`, …) and clears when ready — making the break feel intentional
  - Status for last rage score and last trigger time
  - Accessibility permission status + help entry
- Rage scoring with rolling 5-second window.
- Trigger requirement: 2 consecutive checks above threshold, 0.5s cadence, 30s cooldown.
- Config persisted at:
  - `~/Library/Application Support/RageQuitDetector/config.json`
  - Menu icon generated at first run: `~/Library/Application Support/RageQuitDetector/menu_icon.png`

## Detector formula

Window features:
- `CPS = keystrokes / 5`
- `mean_gap_ms`
- `anger_key_ratio = (backspace + delete + esc) / total`
- `repeat_ratio = consecutive_repeats / total`

Normalization:
- `speed = clamp((CPS - 6)/6)`
- `burst = clamp((150 - mean_gap_ms)/150)`
- `anger = clamp(anger_key_ratio/0.18)`
- `repeat = clamp(repeat_ratio/0.25)`

Final score:
- `rage = 0.35*speed + 0.30*burst + 0.25*anger + 0.10*repeat`

Thresholds:
- Low: `0.85`
- Med: `0.75`
- High: `0.65`

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run locally

```bash
python -m ragequit_detector
```

If dependencies are missing, install from `requirements.txt` first.

**Note:** On macOS, when running from a terminal (e.g. `python -m ragequit_detector`), sound uses the built-in `afplay` in a subprocess to avoid crashes. If you package the app (e.g. with PyInstaller), the same behavior applies.

## macOS permissions

Global keyboard monitoring requires Accessibility access:
1. Open **System Settings → Privacy & Security → Accessibility**
2. Enable your terminal app (or the packaged app) that runs this detector.
3. Relaunch the app.

If missing, the menu bar shows `Accessibility: Missing`.

Notifications require permission for the **host app process** (the app that launches RageQuit):
1. Open **System Settings → Notifications**
2. Select the host app (`PyCharm`, `Terminal`, `iTerm`, or `RageQuitDetector.app`)
3. Enable **Allow Notifications**
4. Choose **Banners** or **Alerts**

## Actions

- **Notification**: Foundation `NSUserNotification` when available, else `osascript display notification`
- **Sound**: On macOS, plays the selected file from `assets/` using `afplay` (subprocess); falls back to `simpleaudio` for `.wav` if needed. Included options: **calm_music.mp3** (30-second calming music, default) and **calm_notification.wav** (short beep). Your choice is saved in config.
- **Lock**: AppleScript (simulates Ctrl+Cmd+Q). On older macOS, uses `CGSession -suspend` if that binary exists (removed in Big Sur+).

Lock requires the same Accessibility permission used for keyboard monitoring. macOS does not support an automatic secure unlock after 30 seconds.

## Tests

```bash
pytest -q
```

Tests cover rage scoring and trigger/cooldown behavior only (no OS hook tests).

## Package as `.app` (PyInstaller)

Install PyInstaller:

```bash
pip install pyinstaller
```

Build with the helper script:

```bash
./scripts/build_app.sh
```

Or run `pyinstaller` manually for custom options.
