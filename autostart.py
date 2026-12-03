"""Start DeskCompy with Windows, only when the user asks for it.

The entry is one value under ``HKCU\\...\\Run``, so it is per-user, needs no
administrator rights, and the same switch removes it again. On other platforms
nothing is written and the switch reports that it is unsupported.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from paths import is_frozen

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
# Task Manager's Startup tab records a disabled entry here. A plain Run value
# can exist while Windows silently refuses to launch it.
APPROVED_KEY = (
    r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
)
VALUE_NAME = "DeskCompy"
_DISABLED_FLAGS = (0x02, 0x06)
log = logging.getLogger("lumen")


def supported() -> bool:
    return sys.platform == "win32"


def _registry():
    if not supported():
        return None
    try:
        import winreg
    except ImportError:  # pragma: no cover - only on non-Windows builds
        return None
    return winreg


def command() -> str:
    """The quoted command Windows should run at sign-in.

    A frozen build points at the executable itself. From source it points at
    the matching ``pythonw.exe`` so no console window flashes up, with
    ``main.py`` as its argument.
    """
    if is_frozen():
        return f'"{Path(sys.executable).resolve()}"'
    executable = Path(sys.executable).resolve()
    if executable.name.lower() in ("python.exe", "python3.exe"):
        windowless = executable.with_name("pythonw.exe")
        if windowless.exists():
            executable = windowless
    main = Path(__file__).resolve().with_name("main.py")
    return f'"{executable}" "{main}"'


def _approval_disabled(data: object) -> bool:
    """Whether a StartupApproved value marks the entry as switched off.

    Windows stores a little binary header: 03 means enabled, 02/06 mean the
    user (or Task Manager) disabled it.
    """
    if not isinstance(data, (bytes, bytearray)) or not data:
        return False
    return data[0] in _DISABLED_FLAGS


def _approval_state(winreg) -> bytes | None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY) as key:
            value, _kind = winreg.QueryValueEx(key, VALUE_NAME)
    except OSError:
        return None
    return value if isinstance(value, (bytes, bytearray)) else None


def _clear_approval(winreg) -> None:
    """Forget a disabled marker so Windows honours the entry again."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, APPROVED_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            try:
                winreg.DeleteValue(key, VALUE_NAME)
            except FileNotFoundError:
                pass
    except OSError:
        pass


def is_enabled() -> bool:
    """True only when Windows will actually run this copy at sign-in."""
    winreg = _registry()
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _kind = winreg.QueryValueEx(key, VALUE_NAME)
    except OSError:
        return False
    if not (isinstance(value, str) and value.strip() == command()):
        return False
    return not _approval_disabled(_approval_state(winreg))


def set_enabled(enabled: bool) -> bool:
    """Add or remove the entry. Returns whether the registry now agrees."""
    winreg = _registry()
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command())
            else:
                try:
                    winreg.DeleteValue(key, VALUE_NAME)
                except FileNotFoundError:
                    pass
    except OSError as exc:
        log.warning("Could not update the startup entry: %s", exc)
        return False
    _clear_approval(winreg)
    return is_enabled() == enabled


def ensure_enabled() -> bool:
    """Re-add the entry when the preference is on but Windows lost it.

    Called once at startup so a moved folder, a wiped Run value, or a
    Task Manager disable heals itself instead of staying broken forever.
    """
    if is_enabled():
        return True
    return set_enabled(True)
