"""Build a Microsoft Store .msix package from the PyInstaller output.

The script stages dist/DeskCompy, renders AppxManifest.xml with the supplied
Partner Center identity values, copies the Store logo assets, and invokes the
Windows SDK MakeAppx.exe tool. Microsoft Store signs the uploaded package, so
this script never signs it.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST_APP = ROOT / "dist" / "DeskCompy"
DIST_EXE = DIST_APP / "DeskCompy.exe"
STAGE_DIR = ROOT / "build" / "msix-staging"
OUTPUT = ROOT / "release" / "DeskCompy-Store.msix"
MANIFEST_TEMPLATE = ROOT / "msix" / "AppxManifest.xml"
ASSETS_DIR = ROOT / "msix" / "Assets"

PLACEHOLDER_PACKAGE_NAME = "__PACKAGE_NAME__"
PLACEHOLDER_PUBLISHER = "__PUBLISHER_CN__"
PLACEHOLDER_PUBLISHER_DISPLAY_NAME = "__PUBLISHER_DISPLAY_NAME__"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build DeskCompy-Store.msix")
    parser.add_argument("--package-name", default=PLACEHOLDER_PACKAGE_NAME)
    parser.add_argument("--publisher", default=PLACEHOLDER_PUBLISHER)
    parser.add_argument(
        "--publisher-display-name",
        default=PLACEHOLDER_PUBLISHER_DISPLAY_NAME,
    )
    return parser.parse_args()


def ensure_pyinstaller_output() -> None:
    if DIST_EXE.is_file():
        return
    print("dist/DeskCompy/DeskCompy.exe is missing; building with PyInstaller...")
    command = [sys.executable, "-m", "PyInstaller", "deskcompy.spec", "--noconfirm"]
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode != 0 or not DIST_EXE.is_file():
        raise SystemExit("PyInstaller build failed; cannot create the MSIX package.")


def find_makeappx() -> Path | None:
    roots = [
        Path(r"C:\Program Files (x86)\Windows Kits\10\bin"),
        Path(r"C:\Program Files\Windows Kits\10\bin"),
    ]
    candidates: list[Path] = []
    for root in roots:
        if root.is_dir():
            for makeappx in root.glob("*/x64/*"):
                if makeappx.is_file() and makeappx.name.lower() == "makeappx.exe":
                    candidates.append(makeappx)
    if not candidates:
        return None
    return sorted(candidates)[-1]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def render_manifest(package_name: str, publisher: str, publisher_display_name: str) -> str:
    text = MANIFEST_TEMPLATE.read_text(encoding="utf-8")
    text = text.replace(PLACEHOLDER_PACKAGE_NAME, package_name)
    text = text.replace(PLACEHOLDER_PUBLISHER, publisher)
    text = text.replace(PLACEHOLDER_PUBLISHER_DISPLAY_NAME, publisher_display_name)
    return text


def main() -> int:
    args = parse_args()

    ensure_pyinstaller_output()

    if STAGE_DIR.exists():
        shutil.rmtree(STAGE_DIR)
    STAGE_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Staging {DIST_APP} into {STAGE_DIR}...")
    shutil.copytree(DIST_APP, STAGE_DIR, dirs_exist_ok=True)

    manifest_text = render_manifest(
        args.package_name,
        args.publisher,
        args.publisher_display_name,
    )
    (STAGE_DIR / "AppxManifest.xml").write_text(manifest_text, encoding="utf-8")

    if not ASSETS_DIR.is_dir():
        raise SystemExit(f"Missing MSIX assets folder: {ASSETS_DIR}")
    target_assets = STAGE_DIR / "Assets"
    if target_assets.exists():
        shutil.rmtree(target_assets)
    shutil.copytree(ASSETS_DIR, target_assets)

    makeappx = find_makeappx()
    if makeappx is None:
        print()
        print("MakeAppx.exe was not found.")
        print("Install the Windows SDK (Appx packaging tools) and try again.")
        print("Expected location:")
        print(r"  C:\Program Files (x86)\Windows Kits\10\bin\*\x64\MakeAppx.exe")
        print(f"Staged files are ready at: {STAGE_DIR}")
        return 1

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists():
        OUTPUT.unlink()

    command = [str(makeappx), "pack", "/d", str(STAGE_DIR), "/p", str(OUTPUT), "/o"]
    print("Running:", " ".join(command))
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode != 0 or not OUTPUT.is_file():
        print("MakeAppx.exe failed.")
        return result.returncode or 1

    print()
    print("Created:", OUTPUT)
    print("Size:", OUTPUT.stat().st_size, "bytes")
    print("SHA-256:", sha256_file(OUTPUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
