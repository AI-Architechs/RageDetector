#!/usr/bin/env bash
set -euo pipefail

if ! command -v pyinstaller >/dev/null 2>&1; then
  echo "pyinstaller is not installed. Run: pip install pyinstaller"
  exit 1
fi

cmd=(
  pyinstaller
  --name RageQuitDetector
  --windowed
  --onedir
  --add-data "assets:assets"
)

if [[ -f assets/icon.icns ]]; then
  cmd+=(--icon assets/icon.icns)
fi

cmd+=(-m ragequit_detector)
"${cmd[@]}"
