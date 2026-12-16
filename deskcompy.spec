# -*- mode: python ; coding: utf-8 -*-
"""DeskCompy onedir build. UPX stays off for a simpler Qt package.

    pyinstaller --noconfirm deskcompy.spec

Ship the ``dist/DeskCompy`` folder. An ``assets`` folder created next to
``DeskCompy.exe`` overrides the images packed into the build.
"""

import importlib.util
import shutil
import sys
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
)

block_cipher = None

# PyWinRT is imported lazily by the Music integration, so a build made in an
# environment that lacks it would silently ship with the integration broken.
# Fail the build with an actionable message and collect every WinRT module
# and binary explicitly when it is present.
winrt_hiddenimports = []
winrt_binaries = []
winrt_datas = []
if sys.platform == "win32":
    required_winrt = (
        "winrt.windows.media.control",
        "winrt.windows.storage.streams",
        "winrt.windows.foundation",
        "winrt.windows.foundation.collections",
    )
    def _is_missing(name):
        try:
            return importlib.util.find_spec(name) is None
        except (ImportError, ModuleNotFoundError):
            return True

    missing = [name for name in required_winrt if _is_missing(name)]
    if missing:
        raise SystemExit(
            "DeskCompy's Windows media integration needs the PyWinRT 3.2.1 "
            "packages from requirements.txt. Install them in this Python "
            "environment before building:\r\n"
            "    python -m pip install -r requirements.txt\r\n"
            "Missing: " + ", ".join(missing)
        )
    winrt_hiddenimports = collect_submodules("winrt")
    winrt_binaries = collect_dynamic_libs("winrt")
    winrt_datas = collect_data_files("winrt")

release_datas = [
    ("LICENSE", "."),
    ("docs/THIRD_PARTY_NOTICES.md", "."),
    ("LICENSES", "LICENSES"),
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=winrt_binaries,
    datas=release_datas + [("assets", "assets")] + winrt_datas,
    hiddenimports=[
        "pynput.keyboard._win32",
        "pynput.mouse._win32",
        "pynput._util.win32",
    ]
    + winrt_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DeskCompy",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version="installer/DeskCompy-version.txt",
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="DeskCompy",
)

# Keep the licence and third-party notices visible beside DeskCompy.exe too.
_dist_app = Path(DISTPATH) / "DeskCompy"
for _source, _name in (
    ("LICENSE", "LICENSE"),
    ("docs/THIRD_PARTY_NOTICES.md", "THIRD_PARTY_NOTICES.md"),
):
    shutil.copy2(Path(SPECPATH) / _source, _dist_app / _name)

_license_dir = Path(SPECPATH) / "LICENSES"
if _license_dir.is_dir():
    shutil.copytree(_license_dir, _dist_app / "LICENSES", dirs_exist_ok=True)
