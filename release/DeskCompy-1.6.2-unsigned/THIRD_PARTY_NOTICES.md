# DeskCompy 1.6.2 — Third-party notices

DeskCompy 1.6.2 is released under the MIT License. See the `LICENSE` file
shipped with this distribution, or https://github.com/akhi-mohammmed-o7/DeskCompy

This file lists the third-party components included in the DeskCompy
distribution, and the licence information that is known for them. It is a
notice file, not a legal opinion.

## Project licence

- **DeskCompy**: MIT License.

## Bundled components (as shipped in this build)

The following components are bundled in the DeskCompy portable archive and
installer build produced from this repository:

- **Python 3.10.11 runtime** (`python310.dll`, `python3.dll`, and related
  support files), PSF License.
- **OpenSSL** (`libcrypto-1_1.dll`, `libssl-1_1.dll`), OpenSSL License and
  SSLeay License.
- **libffi** (`libffi-7.dll`), license per the libffi project.
- **Visual C++ runtime** and **Universal C Runtime** DLLs supplied by the
  build environment, as applicable.
- **Windows API-set and system DLLs** (`api-ms-win-*`, `ucrtbase.dll`, etc.),
  Microsoft Windows system components.
- **PyQt6**, **PyQt6-Qt6** and the bundled Qt libraries, plugins and
  translations, including `Qt6Core.dll`, `Qt6Gui.dll`, `Qt6Widgets.dll`,
  `Qt6Network.dll`, `Qt6Svg.dll`, image format and platform plugins, and
  `qt_*.qm` / `qt_help_*.qm` translation files.
- **PyQt6-sip**.
- **pynput**.
- **psutil**.
- **PyWinRT** Windows Runtime projections:
  `winrt.windows.media.control`,
  `winrt.windows.storage.streams`,
  `winrt.windows.foundation`,
  `winrt.windows.foundation.collections`, and related files.
- **PyInstaller** bootloader and build support. PyInstaller is a build tool
  used to produce this package; it is not part of the installed application’s
  runtime behaviour.

## Known licence information (verified in this build environment)

The information below was taken from the installed package metadata in the
build environment used for this release candidate. It may differ between
environments, package sources, and versions.

- **PyQt6-Qt6** — LGPL v3 (per installed package metadata).
- **PyQt6-sip** — BSD-2-Clause (per installed package metadata).
- **pynput** — LGPLv3 (per installed package metadata).
- **psutil** — BSD-3-Clause (per installed package metadata).
- **Python** — PSF License.
- **OpenSSL** — OpenSSL License and SSLeay License.
- **PyInstaller** — GPLv2-or-later with a special exception for use as a
  build tool.

## Unresolved licensing questions

The following are **not resolved** in this document and must not be treated as
settled:

- **PyQt6**: the installed PyQt6 package metadata used for this build
  identifies GPL-3.0-only, and Riverbank Computing also offers a commercial
  licence for PyQt. Whether the GPL-3.0-only terms apply to the distributed
  DeskCompy binaries, and what notices or source obligations that creates, has
  not been demonstrated here.
- **Qt libraries** bundled with PyQt6-Qt6: Qt is distributed under LGPL/GPL
  and commercial terms. The applicable licence and obligations for the bundled
  Qt DLLs, plugins and translations in this build have not been determined here.
- **PyWinRT / Windows Runtime projections**: licence information was not
  verified for these packages in this document.

If any of the above applies to your use, obtain the relevant licence text and
confirm the obligations before relying on this notice.

## Where to find licence texts

- Project `LICENSE` file shipped with this distribution (MIT).
- Python: PSF License, https://www.python.org/psf/license/
- OpenSSL: https://www.openssl.org/source/license.html
- PyQt6 / PyQt6-Qt6 / PyQt6-sip: licence information from Riverbank Computing
  and the installed package metadata.
- pynput: licence information from the pynput project and installed package
  metadata.
- psutil: licence information from the psutil project and installed package
  metadata.
- PyInstaller: licence information from the PyInstaller project and installed
  package metadata.
- Qt: licence information from The Qt Company and the bundled Qt files.

## Contact

Issues and feedback: https://github.com/akhi-mohammmed-o7/DeskCompy/issues
