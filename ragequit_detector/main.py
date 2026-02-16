from __future__ import annotations

import logging
from pathlib import Path
import sys

if __package__ in (None, ""):
    # Allow direct execution of this file in IDEs.
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from ragequit_detector.config import ConfigManager
    from ragequit_detector.ui import RageQuitMenuBarApp
else:
    from .config import ConfigManager
    from .ui import RageQuitMenuBarApp


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def main() -> None:
    configure_logging()
    package_dir = Path(__file__).resolve().parent
    sound_path = package_dir.parent / "assets" / "calm.wav"

    app = RageQuitMenuBarApp(config_manager=ConfigManager(), sound_path=sound_path)
    app.run()


if __name__ == "__main__":
    main()
