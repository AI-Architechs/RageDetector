# Rage-quit Keyboard Detector (macOS)

A small menu bar app that detects rage typing from global keyboard patterns and nudges you to calm down.

## Privacy

This app does **not** store or log typed characters.
It only keeps in-memory event metadata for the last 5 seconds:
- timestamp
- anger-key category (backspace/delete/esc vs other)
- anonymized repeat fingerprint flag

## Features

- Menu bar app (`rumps`) with:
  - Enable detector toggle
  - Sensitivity (`Low`, `Med`, `High`)
  - Lock mode (`Off` / `On`) — when On, lock screen on both rage and test trigger
  - Sound-on-rage toggle
  - Test trigger action
  - Status for last rage score and last trigger time
  - Accessibility permission status + help entry
- Rage scoring with rolling 5-second window.
- Trigger requirement: 2 consecutive checks above threshold, 0.5s cadence, 60s cooldown.
- Config persisted at:
  - `~/Library/Application Support/RageQuitDetector/config.json`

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

## macOS permissions

Global keyboard monitoring requires Accessibility access:
1. Open `System Settings -> Privacy & Security -> Accessibility`
2. Enable your terminal app (or packaged app) that runs this detector.
3. Relaunch the app.

If missing, the menu bar shows `Accessibility: Missing`.

## Actions

- **Notification**: Foundation `NSUserNotification` when available, else `osascript display notification`
- **Sound**: plays `assets/calm.wav` using `simpleaudio`
- **Lock**: AppleScript (simulates Ctrl+Cmd+Q). On older macOS, uses `CGSession -suspend` if that binary exists (removed in Big Sur+).

Note: Lock requires the same Accessibility permission used for keyboard monitoring. macOS does not support an automatic secure unlock after 30 seconds.

## Tests

```bash
pytest -q
```

Tests cover rage scoring and trigger/cooldown behavior only (no OS hook tests).

## Package as `.app` (PyInstaller)

Install pyinstaller:

```bash
pip install pyinstaller
```

Build with helper script:

```bash
./scripts/build_app.sh
```

Or run `pyinstaller` manually if you want custom options.
