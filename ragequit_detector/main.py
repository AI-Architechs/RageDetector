from __future__ import annotations

import logging
import struct
from pathlib import Path
import sys
import zlib

if __package__ in (None, ""):
    # Allow direct execution of this file in IDEs.
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from ragequit_detector.config import APP_SUPPORT_DIR, ConfigManager
    from ragequit_detector.ui import RageQuitMenuBarApp
else:
    from .config import APP_SUPPORT_DIR, ConfigManager
    from .ui import RageQuitMenuBarApp


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def ensure_menu_icon() -> Path:
    icon_path = APP_SUPPORT_DIR / "menu_icon.png"
    if icon_path.exists():
        return icon_path

    APP_SUPPORT_DIR.mkdir(parents=True, exist_ok=True)

    width = height = 18
    rows: list[bytes] = []
    for y in range(height):
        row = bytearray([0])  # PNG row filter byte
        for x in range(width):
            alpha = 0
            if 3 <= x <= 5 and 3 <= y <= 14:
                alpha = 255
            if 5 <= y <= 7 and 5 <= x <= 12:
                alpha = 255
            if 8 <= y <= 10 and 10 <= x <= 12:
                alpha = 255
            if 10 <= y <= 14 and x == y - 1:
                alpha = 255
            row.extend((0, 0, 0, alpha))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def png_chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw, 9)
    image = signature + png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", idat) + png_chunk(b"IEND", b"")
    icon_path.write_bytes(image)
    return icon_path


def main() -> None:
    configure_logging()
    package_dir = Path(__file__).resolve().parent
    assets_dir = package_dir.parent / "assets"
    config_manager = ConfigManager()
    config = config_manager.load()
    sound_path = assets_dir / config.sound_file
    icon_path = ensure_menu_icon()

    app = RageQuitMenuBarApp(
        config_manager=config_manager,
        sound_path=sound_path,
        icon_path=icon_path,
        assets_dir=assets_dir,
    )
    app.run()


if __name__ == "__main__":
    main()
