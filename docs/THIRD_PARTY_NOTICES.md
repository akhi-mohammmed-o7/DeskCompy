# DeskCompy 1.6.2 — Third-party notices and licensing audit

DeskCompy's own source is released under the MIT License. See the `LICENSE`
file shipped with this distribution or
https://github.com/akhi-mohammmed-o7/DeskCompy

This file lists third-party components bundled in the Windows build and what
was verified in the build environment. It is shipped beside `DeskCompy.exe`
in the onedir build, installer and portable package, together with the project
`LICENSE`. It is a technical audit and notice file, **not a legal opinion**.
It does not by itself make a binary distribution compliant with third-party
licences.

## Verified component table

Metadata was read from the installed packages (Python 3.10.11, Windows) and
from PyPI. The bundled Qt DLLs report version 6.12.0.0.

| Component | Version | Licence (as stated by package metadata / upstream) | Bundled in distribution? | Assessment |
| --- | --- | --- | --- | --- |
| DeskCompy | 1.6.2 | MIT | App code and exe | Own project licence; MIT is compatible with GPLv3, but see the PyQt6 row. |
| Python runtime and stdlib | 3.10.11 | PSF License (PSF-2.0) | `python310.dll`, `python3.dll`, stdlib in `base_library.zip`/PYZ | Notices and PSF licence text required. |
| PyQt6 | 6.12.0 | **GPL-3.0-only** (metadata `License-Expression: GPL-3.0-only`; shipped LICENSE is GNU GPL v3) or commercial from Riverbank Computing | `PyQt6/*.pyd` and Qt bindings | **Unresolved potential blocker.** PyQt6 is GPLv3, not LGPL. If GPLv3 applies to the distributed binary, the combined work must be distributed under GPLv3 terms with complete corresponding source and GPLv3 notices, not MIT alone. Commercial licence is the alternative. Needs legal review. |
| PyQt6-Qt6 / Qt 6 | 6.12.0 | **LGPL-3.0** (metadata `License: LGPL v3`; shipped LICENSE is LGPLv3); Qt also offers GPLv3/commercial terms | `Qt6Core.dll`, `Qt6Gui.dll`, `Qt6Widgets.dll`, `Qt6Network.dll`, `Qt6Svg.dll`, plugins and translations | LGPLv3 obligations apply: licence text, notices, source availability for Qt, and ability for users to replace/relink the LGPL libraries. Onedir DLLs can be replaced, but this must be checked and documented. Not covered by MIT alone. |
| PyQt6-sip | 13.13.0 | BSD-2-Clause (metadata and shipped LICENSE verified) | `PyQt6/*.pyd` support | Acceptable with copyright/licence notice and BSD-2-Clause text. |
| pynput | 1.8.2 | LGPL-3.0 (metadata `LGPLv3`; shipped `COPYING.LGPL` verified) | Bundled Python module (input hooks) | LGPLv3 obligations: licence text, notices, source availability, and replacement rights. Needs compliance review for the frozen app. |
| psutil | 7.2.2 | BSD-3-Clause (metadata and shipped LICENSE verified) | `_psutil_windows.pyd` | Acceptable with BSD-3-Clause notice and text. |
| PyWinRT (`winrt-runtime`, `winrt-Windows.Media.Control`, `winrt-Windows.Storage.Streams`, `winrt-Windows.Foundation`, `winrt-Windows.Foundation.Collections`) | 3.2.1 | **MIT** (PyPI `License-Expression: MIT`; package metadata; upstream https://github.com/pywinrt/pywinrt) | `_winrt*.pyd` and `.pyi` files | Acceptable with MIT notice and text. Previously listed as unverified; now verified from metadata/PyPI. |
| six | 1.17.0 | MIT (metadata verified; pynput dependency) | Bundled with pynput | Acceptable with MIT notice. |
| OpenSSL | 1.1.x DLLs | OpenSSL License and SSLeay License (as shipped by Python) | `libcrypto-1_1.dll`, `libssl-1_1.dll` | Notice and licence text required; OpenSSL 1.1 licence has advertising/attribution clauses. |
| libffi | 7 | MIT-style libffi licence | `libffi-7.dll` | Notice and licence text required. |
| Visual C++ / Windows runtime DLLs | Build environment | Microsoft Visual C++ Redistributable terms; Windows system components | `VCRUNTIME140.dll`, `VCRUNTIME140_1.dll`, `msvcp140.dll`, `ucrtbase.dll`, `api-ms-win-*` | Redistributable under Microsoft terms; no relicensing. |
| PyInstaller bootloader | 6.22.3 | GPL-2.0-or-later with a special exception allowing distribution of non-free programs | Bootloader inside `DeskCompy.exe` | Acceptable under the exception; keep the exception/licence notice with the build tooling. Build-time tool itself is not part of the runtime logic. |
| PyInstaller hooks-contrib | 2026.10 | GPL-2.0-or-later for standard hooks; Apache-2.0 for runtime hooks | Build-time hooks; runtime hooks may be bundled | Preserve licence notices; not a distribution blocker by itself. |
| Build-only helpers (`altgraph` 0.17.5, `pefile` 2024.8.26, `pywin32-ctypes` 0.2.3) | — | MIT / MIT / BSD-3-Clause | Build-time only (not runtime libraries) | Notices only; not shipped as app functionality. |

## What is verified, and what is not

Verified in this audit:

- Installed package metadata and shipped licence files for PyQt6, PyQt6-Qt6,
  PyQt6-sip, pynput, psutil, six, PyInstaller and pyinstaller-hooks-contrib.
- PyPI metadata for the PyWinRT 3.2.1 packages (`License-Expression: MIT`).
- The bundled Qt DLL file versions (`6.12.0.0`) and the presence of 15 Qt
  plugins, 99 translation files, `python310.dll`, OpenSSL 1.1 DLLs,
  `libffi-7.dll` and VC/UCRT DLLs in `dist/DeskCompy`.
- The built `DeskCompy.exe` PE metadata reports ProductName `DeskCompy`,
  FileVersion `1.6.2` and ProductVersion `1.6.2`, and the installer reports
  ProductVersion `1.6.2`. Both are unsigned (`NotSigned`).
- `LICENSE` and `THIRD_PARTY_NOTICES.md` are present beside `DeskCompy.exe`
  and inside the portable package.

Not determined here (requires legal advice):

- Whether distributing the DeskCompy binary under GPLv3 terms (because of
  PyQt6) is acceptable to the owner, or whether a commercial PyQt licence is
  required for an MIT-only distribution.
- The exact LGPLv3 compliance package needed for Qt 6 and pynput when they are
  bundled by PyInstaller (notices, full licence texts, source offer, and a
  workable relinking/replacement mechanism).
- Whether the current notice file, which ships only the MIT `LICENSE`, meets
  the notice requirements for any of the above components.

## Distribution blockers and required steps

Potentially blocking until resolved:

1. **PyQt6 GPL-3.0-only.** The current binary includes GPLv3 PyQt6. The
   repository and website describe DeskCompy as MIT-only. Shipping this binary
   under MIT alone does not resolve PyQt6's GPLv3 obligations. Either:
   - distribute the binary under GPLv3-compatible terms with GPLv3 licence
     text, complete corresponding source and notices, after confirming this is
     acceptable (MIT-licensed source can be included in a GPLv3 work, but the
     combined binary is then GPLv3, not MIT-only); or
   - obtain a commercial PyQt licence; or
   - replace PyQt6 with an LGPL option in a future release (not done here).
2. **Qt 6 LGPLv3.** Include the LGPLv3 licence text, Qt copyright notices,
   source availability information, and confirm relinking/replacement rights
   for the bundled Qt DLLs/plugins.
3. **pynput LGPLv3.** Include the LGPLv3 licence text, copyright notice,
   source availability information, and confirm replacement rights for its
   bundled Python module.
4. **Notice file contents.** The distributed `LICENSE` is only MIT and
   `THIRD_PARTY_NOTICES.md` is a summary notice. Full licence texts for
   GPLv3, LGPLv3, BSD, PSF, OpenSSL, MIT (PyWinRT/six/etc.) and the
   PyInstaller exception are not bundled as complete licence files.
5. **Source for the published binary.** The preserved
   `release/DeskCompy-1.6.2-unsigned` artifacts were built before the update
   checker and the latest fixes. Locally rebuilt artifacts in
   `release/DeskCompy-1.6.2-verified-unsigned` come from the current working
   tree, which is still uncommitted. Any public binary release must be built
   from the final tagged commit (the release workflow does this), and
   corresponding-source obligations must be met from that same commit.

## Where to find upstream licence texts

- MIT (DeskCompy): repository `LICENSE`.
- Python: https://www.python.org/psf/license/
- PyQt6: https://www.riverbankcomputing.com/software/pyqt/ and installed
  `GPL-3.0-only` licence text.
- Qt 6: https://www.qt.io/licensing/open-source-lgpl-obligations and the
  LGPLv3 text shipped with PyQt6-Qt6.
- PyQt6-sip: installed BSD-2-Clause licence text.
- pynput: installed `COPYING.LGPL` (LGPLv3).
- psutil: installed BSD-3-Clause licence text.
- PyWinRT: https://github.com/pywinrt/pywinrt (MIT).
- PyInstaller: installed `COPYING.txt` (GPLv2+ with bootloader exception).
- OpenSSL: https://www.openssl.org/source/license.html
- libffi: https://github.com/libffi/libffi/blob/master/LICENSE

## Contact

Issues and feedback: https://github.com/akhi-mohammmed-o7/DeskCompy/issues

## Bundled licence texts

The Windows build now ships complete standard licence texts in the `LICENSES/`
directory beside `LICENSE` and this notice file:

- `LICENSES/GPL-3.0.txt` — GNU General Public License v3.0 (PyQt6).
- `LICENSES/LGPL-3.0.txt` — GNU Lesser General Public License v3.0
  (Qt 6 and pynput).
- `LICENSES/BSD-3-Clause.txt` — BSD 3-Clause License (psutil and similar
  components).

DeskCompy's own source code is released under the MIT License in `LICENSE`.
The distributed Windows binary also contains GPLv3/LGPLv3 components. Shipping
the binary does not make those components MIT-licensed. The combined binary
must follow the obligations of the bundled components, including their licence
texts, notices, and any source-availability or relinking terms that apply.
