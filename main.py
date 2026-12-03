"""DeskCompy — a desk lantern that listens to rhythm, never to words.

Run from this folder:

    python main.py

No console window:

    launch.bat

Package later (after ``pip install pyinstaller``):

    pyinstaller --noconfirm deskcompy.spec

The executable looks for an ``assets`` folder beside it first, so images can
be swapped without rebuilding.

Startup is deliberately crash-safe: ``pythonw`` has no console, so a silent
failure is impossible to diagnose. Everything is logged to
``%APPDATA%\\DeskCompy\\deskcompy.log`` and a Qt-free message box explains a
fatal error, even when PyQt6 itself is the thing that is missing.
"""

from __future__ import annotations

import ctypes
import logging
import logging.handlers
import os
import sys
import traceback
from pathlib import Path

APP_DISPLAY = "DeskCompy"


def _config_dir() -> Path:
    """The same folder paths.py uses, resolved without importing Qt."""
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) / APP_DISPLAY if appdata else Path.home() / ".config" / "deskcompy"
    try:
        base.mkdir(parents=True, exist_ok=True)
    except OSError:
        base = Path(os.environ.get("TEMP", ".")) / APP_DISPLAY
        try:
            base.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
    return base


def _log_file() -> Path:
    return _config_dir() / "deskcompy.log"


def _configure_logging() -> None:
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    try:
        handler = logging.handlers.RotatingFileHandler(
            _log_file(), maxBytes=512_000, backupCount=1, encoding="utf-8"
        )
        handler.setFormatter(formatter)
        root.addHandler(handler)
    except OSError:
        pass
    # Keep console output when there is a console (source runs), but never rely
    # on it: pythonw hands the process sys.stderr = None.
    if sys.stderr is not None:
        console = logging.StreamHandler()
        console.setFormatter(formatter)
        root.addHandler(console)


def _fatal(message: str) -> None:
    """Show a failure without needing Qt, which may be what failed."""
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.MessageBoxW(
                None, message, "DeskCompy could not start", 0x00000010
            )
            return
        except Exception:
            pass
    if sys.stderr is not None:
        print(message, file=sys.stderr)


def _install_excepthook() -> None:
    log = logging.getLogger("lumen")

    def _hook(exc_type, exc_value, exc_tb) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        log.critical(
            "Unhandled exception", exc_info=(exc_type, exc_value, exc_tb)
        )

    sys.excepthook = _hook


def main() -> int:
    try:
        _configure_logging()
    except Exception:
        pass
    log = logging.getLogger("lumen")
    _install_excepthook()
    log.info(
        "Starting DeskCompy (exe=%s, frozen=%s, cwd=%s)",
        sys.executable,
        bool(getattr(sys, "frozen", False)),
        os.getcwd(),
    )

    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication

        from paths import APP_NAME, VERSION
        from ui_engine import CompanionWindow

        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        app.setApplicationVersion(VERSION)
        app.setOrganizationName("DeskCompy")
        app.setQuitOnLastWindowClosed(True)

        window = CompanionWindow()
        app.aboutToQuit.connect(window.shutdown)
        window.show()
        log.info("Window shown; entering the event loop")
        code = app.exec()
        log.info("Event loop finished with code %s", code)
        return code
    except BaseException:
        detail = traceback.format_exc()
        log.exception("DeskCompy failed to start")
        last = detail.strip().splitlines()[-1] if detail.strip() else "Unknown error"
        _fatal(
            "DeskCompy could not start.\n\n"
            f"{last}\n\n"
            f"Details were written to:\n{_log_file()}"
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
