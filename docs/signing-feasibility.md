# DeskCompy 1.6.2 — free code signing feasibility and preparation

Status: **preparation only**. Nothing was submitted, purchased, signed, committed
or published. No signing keys or certificates were created. No workflow,
installer, release artifact or user data was changed. This document adds to
[signing.md](signing.md); it does not replace it.

> **Historical snapshot (15 December 2026).** Some current-state facts recorded
> below changed during final verification on 16 December 2026: `DeskCompy.exe`
> now has PE version metadata (`1.6.2`), `LICENSE` and
> `THIRD_PARTY_NOTICES.md` are bundled beside the exe and in the packages, and
> final unsigned artifacts were rebuilt in
> `release/DeskCompy-1.6.2-verified-unsigned/`. See
> [security-audit-1.6.2.md](security-audit-1.6.2.md) and
> [release-1.6.2-publication-plan.md](release-1.6.2-publication-plan.md) for
> current status. The signing analysis below remains a historical record.

Checked on 15 December 2026 against the repository working tree and the local
unsigned 1.6.2 release candidate. Online conditions change; re-check official
pages before submitting anything.

## 1. Scope, sources and evidence

Inspected:

- Repository at HEAD `4d5fe26` with the existing uncommitted 1.6.2 changes.
- Local build `dist/DeskCompy/` and local RC directory
  `rc/DeskCompy-1.6.2-unsigned/`.
- `requirements.txt`, `deskcompy.spec`, `installer/DeskCompy.iss`,
  `.github/workflows/release.yml`, and the application modules
  (`paths.py`, `autostart.py`, `custom.py`, `backup.py`, `feedback.py`,
  `main.py`, `sysmon.py`, `tracker.py`, `integrations/`).
- Installed package metadata and PE version information in the local build.

Local build facts:

- `dist/DeskCompy/` has 217 files. `DeskCompy.exe` is 2,286,054 bytes and
  `_internal/` has 216 files (89,187,188 bytes). No `deskcompy.log` or user
  data was written.
- Local `dist/DeskCompy/_internal/python310.dll` is Python 3.10.11.
  The release workflow uses Python 3.12. This audit describes the local RC;
  a CI-built release will bundle a Python 3.12 runtime (also PSF licensed).
- `DeskCompy.exe` has no PE version resource: FileVersion, ProductVersion and
  ProductName are empty. `Get-AuthenticodeSignature` reports `NotSigned`.
- `rc/DeskCompy-1.6.2-unsigned/DeskCompy-Setup.exe` has ProductName
  `DeskCompy`, ProductVersion `1.6.2`, and `NotSigned`.
- The build tree contains **no licence or notice files** (`LICENSE`,
  `COPYING`, `NOTICE` and similar are absent).

Local unsigned RC hashes (unchanged):

```
361776ec30344704f6d3a04ea14fc639b0a816eb6d524ab46e8c16131df7d610  DeskCompy-Setup.exe
0a210523e4678dda6ca8af02089af9f6c608a3bc098f40927e5ce960534b8dc1  DeskCompy-Portable.zip
2ffc478b85c27be6e2a3ce880a6fe13e7461b795e8a4b4398b10f70aa8440887  SHA256SUMS.txt
```

## 2. Phase 1 — dependency and licence audit

### Runtime components included in the Windows build

| Component | Version | Licence | Source / notes | Dual-licensed? | In dist? |
| --- | --- | --- | --- | --- | --- |
| DeskCompy source and original vector art | 1.6.2 (working tree) | MIT (`LICENSE`) | This repository | No | Built into `DeskCompy.exe` / PYZ / assets |
| PyQt6 | 6.12.0 | Wheel metadata: `GPL-3.0-only`. Riverbank also sells a commercial licence. | Riverbank Computing, PyPI | **Yes** (GPL v3 / commercial) | Compiled modules under `_internal/PyQt6` |
| PyQt6-Qt6 (Qt 6 libraries) | 6.12.0 | Wheel metadata: `LGPL v3`. Upstream Qt 6 is offered under LGPLv3, GPLv3 and commercial terms. | The Qt Company, PyPI wheel | **Yes** (LGPLv3/GPLv3/commercial) | `Qt6Core`, `Qt6Gui`, `Qt6Network`, `Qt6Svg`, `Qt6Widgets`; 15 Qt plugins; 99 Qt translation `.qm` files; `opengl32sw.dll`; MSVC runtime DLLs |
| PyQt6-sip | 13.13.0 | BSD-2-Clause | Riverbank Computing | No | Extension module inside `_internal/PyQt6` |
| Python runtime + standard library | 3.10.11 in local dist (3.12 in CI) | PSF License 2.0 (plus bundled third-party components with permissive licences) | Python Software Foundation / python.org | No | `python310.dll`, `python3.dll`, `base_library.zip`, stdlib `.pyd` files |
| pynput | 1.8.2 | LGPLv3 | pynput project | No | Pure Python inside PYZ archive (no separate file) |
| psutil | 7.2.2 | BSD-3-Clause | psutil project | No | `_internal/psutil/_psutil_windows.pyd` |
| PyWinRT runtime + Windows.Media.Control, Windows.Storage.Streams, Windows.Foundation, Windows.Foundation.Collections | 3.2.1 each | MIT (wheel metadata `License-Expression: MIT`) | PyWinRT project | No | `_internal/winrt/*.pyd`, `.pyi`, `runtime`, `system`, `windows` modules |
| PyInstaller bootloader | 6.22.3 | GPLv2-or-later with PyInstaller bootloader exception (permits building/distributing non-free programs) | PyInstaller project | No | Embedded in `DeskCompy.exe`; used as build tool |
| OpenSSL libraries | 1.1.1t PE version | OpenSSL / SSLeay permissive terms (bundled by CPython for `ssl`) | The OpenSSL Project, bundled with CPython | No | `libcrypto-1_1.dll`, `libssl-1_1.dll` |
| libffi | File has no PE version | libffi licence (MIT-style) | libffi, bundled with CPython | No | `libffi-7.dll` |
| Microsoft Visual C++ runtime / Universal CRT | `VCRUNTIME140` / `VCRUNTIME140_1` 14.29.30139.0; `ucrtbase.dll` 10.0.26100.1742; `msvcp140.dll` 14.29.30157.0 (PyWinRT) and `MSVCP140*.dll` 14.44.35211.0 (Qt bin); `api-ms-win-crt-*`, `api-ms-win-core-*` | Microsoft Visual C++ Redistributable / Windows SDK redistribution terms | Microsoft, bundled with CPython/Qt/PyWinRT wheels | No | Yes |
| Qt image/platform plugins (`qjpeg`, `qgif`, `qico`, `qsvg`, `qtiff`, `qwebp`, `qwindows`, etc.) | Part of Qt 6.12.0 | Covered by Qt 6 terms (LGPLv3/GPLv3/commercial plus bundled third-party notices) | Qt Company / PyQt6-Qt6 wheel | Yes (as Qt) | 15 plugin DLLs under `_internal/PyQt6/Qt6/plugins` |
| Application assets | 1.6.2 | Original project work (README says vector art is original) | This repository | No | `_internal/assets/PLACE_IMAGES_HERE.txt` |

### Build-only tools (not runtime components)

PyInstaller 6.22.3, pyinstaller-hooks-contrib 2026.10, altgraph 0.17.5 (MIT),
pefile 2024.8.26 (MIT), pywin32-ctypes 0.2.3 (BSD-3-Clause), packaging 26.2
(Apache-2.0 or BSD-2-Clause), setuptools 65.5.0 (MIT), pip. These are installed
to build the release; they are not separately shipped in `_internal/`.

### What is confirmed and what is unresolved

Confirmed:

- DeskCompy's own repository code is MIT only.
- PyQt6 6.12.0 declares `GPL-3.0-only` in its wheel metadata; Riverbank sells
  a commercial PyQt licence (dual licensing).
- PyQt6-Qt6 6.12.0 declares `LGPL v3`; Qt 6 itself is offered under LGPLv3,
  GPLv3 and commercial licences.
- `DeskCompy.exe` embeds the PyInstaller bootloader and packages Python code
  and Qt/PyQt6 binaries into one distributed application.
- The distributed build currently includes **no third-party licence texts or
  notices**.

Unresolved (no legal conclusion is given here):

1. The Windows binary bundles PyQt6 under GPLv3/or-commercial and Qt 6 under
   LGPLv3/GPLv3/commercial. The repository's MIT `LICENSE` alone does not
   restate the obligations of those bundled components. Whether DeskCompy's
   current distribution satisfies all GPLv3/LGPLv3 obligations (including
   notices, licence texts, corresponding source and relinking terms) needs a
   licensing review by the owner.
2. The exact licence of every bundled Qt translation and plugin, and of
   third-party code inside Qt/OpenSSL/Python, should be covered by a proper
   third-party notices file before any signed release. None exists today.
3. GitHub Actions release builds use Python 3.12, while the local RC was built
   with Python 3.10.11. A release audit should be rerun on the exact CI-built
   artifact.

## 3. Phase 2 — SignPath Foundation eligibility

Sources read: <https://signpath.org/terms>, <https://signpath.org/apply>,
SignPath docs on projects, users, origin verification, GitHub trusted build
systems, artifact configuration and build-system integration (2026-12-15).

### Verdict: clarification required

This is neither a confirmed "eligible" nor a confirmed "ineligible" result.
Most conditions are met, but the published licence condition does not clearly
answer how an upstream GPLv3/commercial dual-licensed runtime (PyQt6/Qt) is
treated. Only SignPath can answer that. Do not submit an application or claim
eligibility before the owner reviews the answer.

### Condition-by-condition assessment

| Published condition | DeskCompy status | Assessment |
| --- | --- | --- |
| No malware / potentially unwanted programs | Local companion app, no telemetry; the only network request is the opt-in update check (one HTTPS GET to GitHub's public Releases API); source public. | Met. |
| OSI-approved open-source licence with **no commercial dual-licensing for all components** | Repo is MIT. Distributed build bundles PyQt6 (GPLv3/commercial) and Qt 6 (LGPLv3/GPLv3/commercial). | **Unresolved — clarification needed.** |
| No proprietary, non-open-source component (especially maintainer code) | All DeskCompy code is public; dependencies are open source; System Libraries are allowed. | Met for own code; depends on licence question above. |
| Maintained and already released in the form to be signed | Releases 1.6.0/1.6.1 exist as Setup EXE and Portable ZIP; 1.6.2 is in preparation. | Met. |
| Functionality documented on download page | README and GitHub Pages describe the app. | Met. |
| Respect privacy and security | No data sent; privacy section in README; media/input data stay in memory. | Met; a formal privacy policy URL/statement for the website is still needed for the SignPath policy section. |
| Announce system changes and provide uninstallation | Start-with-Windows is opt-in; Inno Setup uninstaller exists. | Met. |
| Code signing policy on home/download pages | The exact required policy section and wording are **not present** on README/website yet. | Gap to fix before/after approval. |
| Team roles, MFA, approvals | Single-maintainer project; roles, MFA and Approver structure not yet set up on SignPath. | Owner action. |

### Specific questions investigated

1. **Does PyQt6 dual licensing make DeskCompy ineligible?**
   The terms say: "The project must use an OSI-approved Open Source license
   without commercial dual-licensing for all components." PyQt6 is
   GPLv3-or-commercial and Qt 6 is LGPLv3/GPLv3-or-commercial. A literal
   reading could exclude DeskCompy because a bundled component is commercially
   dual-licensed, even though DeskCompy's own code is MIT. The terms do not
   publish an exception for upstream libraries that happen to be dual-licensed.
   This is the key open question.

2. **Does the actual GPLv3 distribution arrangement change it?**
   DeskCompy could distribute its combined binary under GPLv3-compatible terms
   (MIT code is compatible with GPLv3), with PyQt6/Qt notices, licence texts
   and source access. That may address PyQt6's own licence obligations, but it
   does not change that PyQt6 is commercially dual-licensed upstream. Whether
   SignPath treats that as acceptable is their decision under the published
   wording; it is not settled by the terms. Also, the current build does not
   yet include the notices/licence texts needed for such a distribution.

3. **Can bundled third-party libraries be included unsigned?**
   Yes, the terms explicitly allow: "You may include unsigned binaries of
   upstream OSS projects, e.g. DLL files, in your signed packages, e.g. MSI
   installers." SignPath also encourages asking upstream projects to sign
   their own binaries and reserves the right to require only signed program
   and library files in the future. SignPath's artifact-configuration guidance
   says to exclude third-party components that should not be signed with the
   project certificate, and optionally verify their existing signatures.

4. **Which binaries may be signed using the project's subscription?**
   Only the project's own binaries built from its own source and build scripts.
   For DeskCompy that means the project-maintained artifacts:
   `DeskCompy.exe` (built by the repo's PyInstaller spec) and
   `DeskCompy-Setup.exe` (built by the repo's Inno Setup script). The Inno
   Setup uninstaller stub is generated at build/install time and is not
   currently in the signing plan. PyQt6/Qt DLLs, plugins, Python DLLs,
   PyWinRT `.pyd` files, psutil, OpenSSL and Microsoft runtime DLLs are
   upstream components and must **not** be signed with DeskCompy's SignPath
   certificate.

5. **Other SignPath requirements (from the terms and docs):**
   - Code signing policy on home and download/release pages, using the exact
     line "Free code signing provided by SignPath.io, certificate by SignPath
     Foundation", plus team roles/members and a privacy policy link/statement.
   - MFA for SignPath and the source repository accounts (GitHub).
   - Defined roles: Authors, Reviewers, Approvers. Every release needs manual
     approval; a single deny aborts a request.
   - Verifiable build from source; for OSS, trusted build system verification
     and origin verification are required. GitHub's connector checks that the
     build came from a GitHub workflow, that all jobs leading to the signing
     request ran on GitHub-hosted agents, that the artifact was stored as a
     GitHub workflow artifact, and that origin metadata came from GitHub.
   - Artifact configuration metadata restrictions: all signed binaries must
     have Product Name set to the project name and Product Version set to the
     same value in each build, enforced in SignPath.
   - Every release signed by SignPath Foundation's certificate shows SignPath
     Foundation as publisher. SignPath also states that for executable
     downloads it wants a "certain verifiable reputation"; this is a soft
     criterion and can lead to refusal for small projects. Applying is not a
     right to a certificate.

   Current gaps against these rules: `DeskCompy.exe` has no PE version
   resource (so no Product Name/Product Version metadata); there is no Code
   signing policy section; roles/MFA/SignPath organization do not exist yet;
   current release workflow has no signing stage (must not be activated
   without approval).

### SignPath enquiry (sent; response received)

The eligibility enquiry was sent to `support@signpath.io`, the SignPath Support
address verified before use. A response was received from SignPath (Phillip).
The full correspondence record, the published application requirements, and the
current eligibility status are in `docs/signing.md`.

The enquiry draft used for the message is preserved in
`docs/signpath-enquiry-draft.md` for reference.

Subject: Pre-application question: DeskCompy (MIT) with bundled PyQt6/Qt 6 —
how does the dual-licensing condition apply?

> Hello SignPath Foundation team,
>
> I am preparing an application for DeskCompy, an open-source Windows desktop
> companion app. No application has been submitted yet.
>
> Project: https://github.com/akhi-mohammmed-o7/DeskCompy
> Licence of repository code: MIT (`LICENSE`)
> Releases: https://github.com/akhi-mohammmed-o7/DeskCompy/releases
> (Windows x64 installer `DeskCompy-Setup.exe` and portable ZIP
> `DeskCompy-Portable.zip`; current release is unsigned)
> Build: GitHub Actions on `windows-latest` using PyInstaller onedir and Inno
> Setup. The app is local-only: no telemetry or automatic network traffic; the only network request is the opt-in update check (one HTTPS GET to GitHub's public Releases API when the user opens it).
>
> I want to confirm eligibility before applying, because our Windows build
> bundles upstream runtime components:
>
> - PyQt6 6.12.0 (Riverbank Computing): wheel metadata declares GPL-3.0-only;
>   Riverbank also sells a commercial licence (dual licensing).
> - PyQt6-Qt6 6.12.0: wheel metadata declares LGPL v3; Qt 6 upstream is
>   available under LGPLv3, GPLv3 and commercial licences.
> - PyQt6-sip 13.13.0 (BSD-2-Clause), pynput 1.8.2 (LGPLv3),
>   psutil 7.2.2 (BSD-3-Clause), PyWinRT 3.2.1 packages (MIT),
>   Python runtime (PSF), and Microsoft Visual C++ runtime DLLs.
>
> DeskCompy's own source, build scripts and embedded assets are MIT. The
> third-party runtime files are included unsigned. The within-repository MIT
> `LICENSE` is the only licence file currently shipped; I am still reviewing
> GPLv3/LGPLv3 notice and source-availability obligations for the combined
> binary.
>
> My questions:
>
> 1. Does the condition "OSI-approved Open Source license without commercial
>    dual-licensing for all components" make the project ineligible because
>    it bundles PyQt6 (GPLv3/commercial) and Qt 6
>    (LGPLv3/GPLv3/commercial), even though our own code is MIT?
> 2. If not, what licensing/notice arrangement do you expect for the
>    distributed binary that includes PyQt6/Qt? Would distributing the
>    combined application under GPLv3-compatible terms, with third-party
>    notices and corresponding source available, meet your condition, or is
>    the upstream commercial dual licensing a bar regardless?
> 3. Can we sign only our own binaries — `DeskCompy.exe` and
>    `DeskCompy-Setup.exe` — with a SignPath Foundation certificate while the
>    bundled third-party DLLs/PYDs remain unsigned under the "unsigned
>    binaries of upstream OSS projects" condition?
> 4. I have read the requirements for the Code signing policy section, roles,
>    MFA, origin verification and metadata constraints. `DeskCompy.exe`
>    currently has no PE version metadata; I can add it. Should I complete
>    those items and apply, or can you advise on the licensing question first?
>
> Thank you for your help.
>
> [Owner name]
> [Contact email]

Do not send this until the owner approves the wording and is ready to handle
the answer.

## 4. Phase 3 — Microsoft Store alternative

Sources: Microsoft Learn "Steps to open a developer account" (updated
2026-10-29), "Set up your Microsoft Store developer account early"
(2026-11-10), "Get started with Microsoft Store" (2026-08-24), Store readiness
checklist (2026-11-10), Store policies 7.20 (2026-09-15), code-signing options
(2026-11-10), app certification process and package requirements; Store
developer site <https://storedeveloper.microsoft.com/>.

### Free registration route

- The new onboarding path is <https://storedeveloper.microsoft.com/> only.
  Other entry points (Partner Center directly, Visual Studio, Xbox) can show
  the legacy flow.
- With the new flow there is **no registration fee** for Individual or Company
  accounts. Sign in, verify, and continue to Partner Center.
- Individual accounts must use a personal Microsoft account. Company accounts
  can use a personal Microsoft account or a Microsoft Entra ID work account.
- The Store developer page says the onboarding route is determined by
  location. Microsoft's August 2025 announcement says the new individual
  onboarding is available in nearly 200 markets and ID verification is
  supported worldwide. Current Microsoft Learn pages no longer print a
  supported-country list, and community reports exist of some countries
  missing from the dropdown. **India is not excluded in the pages read, but
  current official confirmation specific to India was not found.** Verify
  with the owner's Indian details at sign-up and raise a support ticket if
  India is unavailable.

### Individual vs Company

| | Individual | Company |
| --- | --- | --- |
| Who it is for | Independent developers whose Store distribution is **not in relation to a business, trade or profession**; hobbyists, amateurs, students, personal projects, non-commercial creators. | Organisations, businesses, and independent developers/freelancers whose Store distribution **is in relation to their business, trade or profession**. |
| Login | Personal Microsoft account (MSA). | Personal MSA or Entra ID work account. |
| Verification | Government-issued photo ID plus a selfie, captured on mobile, original document, good lighting. | D-U-N-S number (recommended) or official business documents (incorporation/partnership/registration/tax documents), work email on the organisation's domain (domain proof if not matching); mandatory due diligence, then business and employment verification. Manual review commonly 2-5 business days; up to 3 appeals per verification type. |
| Publisher shown | Developer's own name/profile (pre-filled from verified ID). | Registered business/organisation name; customer support contact required and displayed on the product page in some regions. |
| Changing type | Cannot be converted to Company later; publishing as a company requires a new Company account. | Separate account type chosen at sign-up. |

Store Policy 10.14 also says a Company account is required if the product
requires financial information for primary functionality or if a reasonable
consumer would interpret the app or publisher name as a business entity.

Assessment for DeskCompy: the repository is free and MIT-licensed, and the
current public app has no telemetry, accounts or payments. If the owner
distributes it as a personal, non-commercial project, an Individual account
matches Microsoft's stated criteria. If the owner monetises it, sells
services around it, or distributes it as part of a business, trade or
profession (including freelance work), an Individual account is not
appropriate; a Company account is required and must be created that way from
the start. The owner must confirm the intended status; this preparation does
not assume Individual is appropriate.

### Publisher identity and Microsoft-managed signing

- Store distribution displays the Publisher Display Name from Partner Center
  (and Company support details in some regions), not SignPath Foundation.
- For **MSIX** packages, once the app passes certification, Microsoft
  re-signs the package automatically. No certificate purchase is needed for
  Store distribution. A local development certificate is acceptable for
  local testing but must not be distributed outside the Store.
- The Store signs **MSIX packages submitted and certified for Store
  distribution**. It does not re-sign EXE/MSI installers. For the Store
  MSI/EXE installer path (Store policy 10.2.9), the publisher must provide a
  CA-trusted signature on the installer and all of its PE files; self-signed
  certificates are not accepted. Microsoft's code-signing page confirms that
  Microsoft does not re-sign EXE/MSI installers.

### Store certification requirements (summary)

- Verified developer account; app name reserved in Partner Center.
- MSIX identity values (`Identity/Name`, `Identity/Publisher`,
  `PublisherDisplayName`) must match Partner Center; four-part version
  (Major.Minor.Build.Revision), higher than the installed version for updates;
  Release build.
- Package must target the right device family (PC / Windows 10 or 11 x64);
  package size limit 25 GB (DeskCompy is far below).
- Declare only needed capabilities; restricted capabilities require a written
  explanation in the submission. A full-trust packaged desktop app needs
  `runFullTrust`.
- Store listing: real PNG logos and screenshots, accurate description, age
  rating questionnaire, testability. A privacy policy URL is **always**
  required for Win32/Desktop Bridge packaged apps, even when no personal
  information is collected. DeskCompy's privacy statement is in README and
  SECURITY.md, but a public privacy policy URL must be provided in the store
  listing.
- Certification: security scan (virus/malware), technical compliance using the
  Windows App Certification Kit, content compliance, age rating check. Can
  take up to three business days; listing normally appears within about 15
  minutes after passing. Account verification must be finished before
  submitting.
- Updates are submitted through Partner Center as new MSIX submissions with a
  higher version and go through certification again.

### Fit with DeskCompy distribution and monetisation

- Microsoft Store MSIX is a **separate distribution channel**, not a signing
  service for GitHub/website direct downloads. Publishing there does not sign
  the existing `DeskCompy-Setup.exe`, portable ZIP, or existing website
  download link.
- It fits the current free app model if the owner is a non-commercial
  individual (Individual account) or registered business/freelancer (Company
  account), and if the MSIX compatibility changes in section 5 are accepted.
- Any paid app, add-on, or business-related distribution triggers Company
  account eligibility rules and Store payout/tax setup; those were not
  assessed here.
- The existing website and GitHub releases can continue alongside the Store
  build, but the two channels have different installers, update paths and
  identities. Users must not run both copies at once.

## 5. Phase 4 — MSIX compatibility assessment

### Packaging shape

DeskCompy can be packaged as a full-trust packaged desktop app (Desktop
Bridge style MSIX):

- App files from `dist/DeskCompy/` placed in the package; entry executable
  `DeskCompy.exe`; `EntryPoint="Windows.FullTrustApplication"`.
- Manifest uses `uap10:RuntimeBehavior="packagedClassicApp"` and
  `uap10:TrustLevel="mediumIL"`, with restricted capability `runFullTrust`
  (requires Store explanation on submission). `uap10` attributes require
  Windows 10 version 2004 (build 19041) or later; DeskCompy currently targets
  Windows 10 and 11, so the exact minimum OS version must be chosen and tested.
- Store-specific `AppxManifest.xml`, package logos, and store listing assets
  must be created. Repository `assets/` only contains
  `PLACE_IMAGES_HERE.txt`; app icons/vector art are generated in code, so
  proper PNG package logos and Store screenshots must be produced. Website
  screenshots exist in `docs/screenshots/` (three PNGs) but Store logo sizes
  still need generating.
- Local packaging tools are not present in this environment (`makeappx` is
  not on PATH). No MSIX prototype was built; all findings below are from
  static code and documentation review and need a reversible local prototype
  on a clean test machine.

### Compatibility matrix

| Area | Current implementation | MSIX assessment and required changes | Risk |
| --- | --- | --- | --- |
| System tray | Qt `QSystemTrayIcon`, tray menu, close-to-tray behaviour. | Full-trust packaged desktop app with `runFullTrust` can create tray icons normally. Package needs proper app icon/display name. Must test tray icon, overflow, restore, and exit on a clean install. | Low, unverified in MSIX |
| Windows startup | `autostart.py` writes `HKCU\...\Run` and checks/clears `StartupApproved\Run`, comparing the exact executable path. | **Incompatible as written.** Default MSIX behavior puts HKCU writes into a per-user, per-app private hive, so a Run entry will not launch the app normally and cannot be managed as before. Must use the manifest `desktop:Extension Category="windows.startupTask"` with `EntryPoint="Windows.FullTrustApplication"` and a `desktop:StartupTask` element, and toggle it through `Windows.ApplicationModel.StartupTask` (requires adding a PyWinRT ApplicationModel package or equivalent). User must launch the app once before the startup task registers. `settings.launch_at_start` must map to the task state, and the old HKCU logic must be disabled in packaged mode. Test enable, disable, and Task Manager visibility. | **High — required code and manifest change** |
| GSMTC and PyWinRT media detection | `integrations/media_winrt.py` uses PyWinRT 3.2.1 GSMTC session manager; `.pyd` files and `msvcp140.dll` are in `_internal/winrt/`. | Full-trust packaged apps should be able to call GSMTC without a special capability (GSMTC is available to desktop apps). Package layout must preserve `_internal/winrt` files; VC runtime DLL already bundled. Needs a clean packaged test with Edge/Spotify playing. Store privacy policy must disclose that media metadata and artwork from GSMTC are read and kept in memory. | Medium, unverified in MSIX |
| Edge and Spotify interaction | External media sessions; `integrations/music.py` intentionally has empty app profiles. | No integration registers itself with Edge/Spotify; it only reads Windows sessions. Expected to work unchanged. Browser launch (`QDesktopServices.openUrl`) works in full-trust packaged apps. | Low |
| Floating music player | Separate top-level Qt widget with saved `music_widget_x`/`music_widget_y`. | Standard top-level window in a full-trust packaged app; works like the main window. Position settings follow the AppData location (see below). Test multi-monitor and saved position. | Low |
| User settings and AppData paths | `paths.py` uses `%APPDATA%\DeskCompy` (`settings.json`, `deskcompy.log`, `buddies/`, `backups/`); logs in `main.py` use the same folder. | **Needs a decision and prototype.** Microsoft docs on packaged desktop apps describe default AppData write redirection to a per-package private location merged into the apparent AppData view, with fallback reads from the real AppData, and removal of redirected data on uninstall. Another current Microsoft page says AppData writes pass through for full-trust apps. These pages do not agree cleanly, so the actual Windows 10/11 behavior for this full-trust package must be tested. If virtualized: existing 1.6.1 files may be readable at first, but new files/settings/custom buddies would live in the private store and be deleted on uninstall. If non-virtualized preservation is required, Microsoft's `unvirtualizedResources` restricted capability plus `FilesystemWriteVirtualization` / `RegistryWriteVirtualization` (or Windows 11 per-folder exclusions) can disable it, but that is a restricted capability needing Store justification and is not guaranteed. Alternatively add explicit first-run migration and export/import. | **High — data location and uninstall behaviour risk** |
| Backup and restore | `backup.py` exports/imports `.deskcompy-backup` JSON; default automatic backup folder is `%APPDATA%\DeskCompy\backups`; user can choose another folder in a file dialog; safety backup is saved next to settings. | Export/import to user-chosen folders should work in a full-trust app (file dialogs and user-writable folders are allowed). If AppData is virtualized, default `backups` folder is hidden in the private store and deleted on uninstall. Change the packaged build's default backup folder to a visible non-virtualized folder (for example Documents) or clearly require exporting before uninstall. Test 1.6.1 export -> MSIX import and automatic backup rotation. | Medium-high |
| Custom buddies and image assets | `custom.py` loads from `%APPDATA%\DeskCompy\buddies` then `assets/custom` beside exe / bundled assets; `assets` override next to `DeskCompy.exe` lets users swap images. | `assets` override beside the exe is **read-only** inside the MSIX install folder, so editing `assets\custom` or replacing bundled images beside the exe will no longer work. Bundled assets still load. Custom buddies in AppData follow the AppData virtualization/uninstall issue; migration via backup is available because backups include custom buddies. README/website docs must be updated for the packaged version. | Medium |
| Performance monitoring | `sysmon.py`: psutil; NVIDIA `nvml.dll` via ctypes; Windows PDH GPU counters. | Full-trust mediumIL packaged apps have normal desktop permissions; these local reads are expected to work. No extra capabilities needed. Verify CPU/RAM, NVIDIA and PDH GPU/VRAM readings on a clean packaged install; unavailable sensors already show `n/a`. | Low-medium, unverified in MSIX |
| Updates and uninstallation | No auto-update. "Check for updates" fetches the latest GitHub release metadata from the public API and opens release/download links in the browser. Inno Setup uninstaller removes the LocalAppData install and leaves `%APPDATA%\DeskCompy`. | Store build updates must be delivered by Store submissions; change/disable the GitHub releases update link in the Store build to avoid sending Store users to a parallel EXE/ZIP. Uninstall uses Windows app management, not Inno Setup. Package files and any virtualized AppData/HKCU writes are removed; this conflicts with the current promise that uninstall keeps settings. If data preservation matters, use explicit backup/export advice or the restricted unvirtualized capability. Users moving from 1.6.1 must keep a backup. | **High — update path and uninstall data-loss expectation** |
| Existing 1.6.1 install and data migration | 1.6.1 is a per-user Inno install at `%LOCALAPPDATA%\Programs\DeskCompy` with data in real `%APPDATA%\DeskCompy`. | MSIX installs under `WindowsApps` with a package identity. It can coexist with 1.6.1, but both would show a tray icon, both could start with Windows, and both would share or appear to share data depending on virtualization. There is no automatic in-place upgrade from Inno Setup to MSIX. Migration plan: ask the user to export a `.deskcompy-backup` from 1.6.1, uninstall 1.6.1 (or turn off its Start with Windows), install MSIX, then import the backup; test first-run behavior on a synthetic profile for any merged AppData view. Never use real user data for testing. | **High — migration risk** |
| Input hooks (extra check) | `tracker.py` uses pynput global keyboard/mouse listeners; only event timing is recorded, never key values. | Low-level input hooks work in full-trust packaged apps; Store certification/security review may ask about global input monitoring. Privacy policy and Store listing must explain that only cadence is used, no keystrokes/window titles/screenshots are recorded. | Medium, review risk |
| Qt/WebView-free GUI and WinRT activation | PyQt6/Qt6 DLLs and plugins in package; WinRT activation via PyWinRT. | Full-trust packaged desktop apps can load packaged DLLs and call WinRT; Qt platform plugin path is resolved from the package by PyInstaller. Test window, tray, dialogs, media, and shutdown on a clean machine. | Low-medium, unverified in MSIX |

### Required changes before an MSIX build could work

1. Add a Store-compatible `AppxManifest.xml` (identity, `runFullTrust`,
   `packagedClassicApp`, `mediumIL`, startup task, logos, application icon,
   min OS version) and packaging script using Windows SDK `makeappx` or MSIX
   Packaging Tool.
2. Replace HKCU Run startup with `windows.startupTask` + StartupTask API in
   packaged mode.
3. Decide and test AppData behavior: accept virtualization with migration and
   uninstall warnings, or request `unvirtualizedResources` restricted
   capability to preserve `%APPDATA%\DeskCompy` behaviour.
4. Change the packaged build's default automatic backup folder to a visible
   user folder (or require export before uninstall).
5. Update the packaged build's update link to the Store listing; keep GitHub
   releases for the direct-download build.
6. Add a public privacy policy URL and third-party licence notices.
7. Generate Store PNG logos and use current screenshots.
8. Test on a clean Windows 10/11 VM with Windows App Certification Kit.

## 6. Phase 5 — direct-download signing feasibility

| Existing artifact | Contains | Mobile Store MSIX signing? | SignPath Foundation (if eligible)? |
| --- | --- | --- | --- |
| `DeskCompy-Setup.exe` (Inno Setup) | Installer + per-user uncompressed app payload | **No.** Store does not re-sign EXE/MSI installers; Store MSI/EXE submission requires the publisher's own CA-trusted signature on all PE files. | Yes, in principle: built by the project's Inno Setup script from repo content; needs version metadata and SignPath eligibility. |
| `DeskCompy-Portable.zip` -> `DeskCompy.exe` | PyInstaller onedir app | **No.** Store only signs MSIX packages distributed through the Store. | Yes, in principle: `DeskCompy.exe` is the project's own built executable; needs PE version metadata and eligibility. The ZIP itself has no Authenticode signature. |
| Other first-party executables in the portable package | None; only `DeskCompy.exe` is a first-party EXE. Inno Setup generates `unins000.exe` at install time. | No | Uninstaller stub is not currently signed; would need a signing design (Inno `SignTool`) and SignPath confirmation. |
| Third-party DLLs/PYDs/plugins | PyQt6/Qt, Python, PyWinRT, psutil, OpenSSL, MSVC runtime | No Store signing outside Store MSIX; upstream must sign if wanted. | Must stay unsigned; SignPath permits unsigned upstream binaries inside signed packages. |

Key conclusions:

- Microsoft Store managed signing is **only** for MSIX packages accepted and
  distributed by the Store. It does not sign the existing GitHub/website
  `DeskCompy-Setup.exe`, the portable ZIP's `DeskCompy.exe`, or any standalone
  EXE/MSI. Do not claim that a Store listing signs the website download.
- Microsoft Artifact Signing (formerly Trusted Signing) is about $9.99/month
  and limited to organisations in the USA, Canada, EU, UK (individuals:
  USA/Canada only) per Microsoft's November 2026 code-signing page — not a
  zero-cost route for an individual in India.
- Self-signed certificates are for development/testing only; they are not
  publicly trusted and Microsoft says they block installation for public
  users. They must not be recommended for public distribution.
- OV/EV certificates cost more than the confirmed ₹0 budget.
- Therefore, **no zero-cost publicly trusted signing route for direct EXE
  downloads has been established** unless SignPath clarifies that DeskCompy is
  eligible and approves an application. Until then, existing artifacts stay
  unsigned and labelled as unsigned.

## 7. Recommended zero-cost route

1. **First:** the SignPath enquiry in section 3 has been sent and a reply was
   received; no application has been submitted. Resolve the PyQt6 GPLv3
   licensing question and reply to SignPath before applying. SignPath is the
   only identified zero-cost route to a publicly trusted Authenticode
   signature for the existing direct-download EXE files. A newer free
   programme, Necessary Code Signing (Sweden), may also be worth asking if
   DeskCompy qualifies, but it is not established for this project.
2. If SignPath says DeskCompy is eligible (and accepts the licensing plan),
   implement Architecture A. Before applying, complete the licensing/notice
   work, add PE version metadata to `DeskCompy.exe`, publish the required
   Code signing policy section, and set up MFA/roles.
3. If SignPath declines on PyQt6/Qt dual licensing or reputation, no proven
   free direct-EXE signing route is available within ₹0 besides asking newer
   community programmes such as Necessary Code Signing. Keep the unsigned
   downloads honestly labelled with SHA-256 checksums and SmartScreen
   guidance. Any licensing change or paid certificate would be a separate
   owner decision.
4. **In parallel, optional second channel:** consider Architecture B
   (Microsoft Store MSIX). Individual developer registration is currently
   free in the new onboarding flow (verified on Microsoft Learn, 2026), and
   Microsoft re-signs certified MSIX packages at no cost. This still requires
   the MSIX code changes and data-migration work in section 5, and Store
   policies/eligibility. It gives a trusted Store-signed install and
   Store-managed updates for that channel, but it does not sign the
   GitHub/website downloads.
5. Do not submit anything, activate workflows, purchase services, or change
   release artifacts until the owner gives explicit approval.

## 8. Phase 6 — two possible architectures

### Architecture A — SignPath Foundation signing for direct downloads (if accepted)

**Build process**

1. Keep the current GitHub Actions release path (GitHub-hosted `windows-latest`,
   Python, PyInstaller onedir, Inno Setup) as the base.
2. Add PE version metadata to `DeskCompy.exe` via a PyInstaller version file
   (ProductName `DeskCompy`, consistent ProductVersion, file version).
3. In a new reviewed change after SignPath approval, run PyInstaller, upload
   the unsigned `DeskCompy.exe` as a GitHub workflow artifact, submit it to
   SignPath via the official `SignPath/github-action-submit-signing-request`
   action (or SignPath's documented GitHub integration), download the signed
   file, place it into the onedir tree, then build `DeskCompy-Setup.exe` with
   Inno Setup.
4. Upload `DeskCompy-Setup.exe` as a workflow artifact and submit it for
   signing; download the signed installer. Keep the signing stage gated by
   the presence of SignPath secrets so the workflow still builds unsigned if
   secrets are absent; never mix signed and unsigned file names.
5. Build portable ZIP from the signed onedir tree, then generate
   `SHA256SUMS.txt` over the final signed `DeskCompy-Setup.exe` and ZIP.

**Artifact structure**

- `DeskCompy-Setup.exe` — Authenticode-signed by SignPath Foundation
  certificate; ProductName `DeskCompy`, ProductVersion matching the build.
- `DeskCompy-Portable.zip` — contains signed `DeskCompy.exe` plus unsigned
  upstream `_internal/` files (PyQt6/Qt, Python, PyWinRT, psutil, runtime
  DLLs); add a third-party notices/licence file to the tree.
- `SHA256SUMS.txt` — hashes of the final signed installer and portable ZIP.
- Optional future: signed uninstaller stub if SignPath and Inno SignTool
  integration are designed and approved; currently not included.

**Signing process**

- SignPath organization/project with trusted build system (GitHub) and
  origin verification enabled. Repository URL must match
  `https://github.com/akhi-mohammmed-o7/DeskCompy`; signing policy restricted
  to the release branch/tag rules chosen by the owner.
- Artifact configurations:
  - `DeskCompy.exe`: sign only this file; do not sign `_internal/**`; enforce
    ProductName = `DeskCompy` and ProductVersion = the release version.
  - `DeskCompy-Setup.exe`: sign the installer PE; exclude/do not sign
    embedded/upstream binaries; enforce ProductName/ProductVersion metadata.
- SignPath holds the private key in its HSM; no certificate or private key
  ever enters the repository, GitHub secrets, chat or an AI agent.
- Each signing request is approved by an Approver; SignPath returns the signed
  artifact.

**Approval process**

- Every release: manual approval by an Approver team member in SignPath
  (a single deny aborts). Authors/Reviewers/Approvers must be defined and
  documented; changes from non-committers need review.
- GitHub Actions only submits from the trusted GitHub workflow and
  GitHub-hosted runners; origin verification checks repo, branch, commit and
  build job. A SignPath request cannot be substituted by a manual upload when
  origin verification is enforced.
- The release workflow runs only after the owner creates a tag/release; no
  tag, release or workflow activation is part of this preparation.

**Credential and secret management**

- GitHub Actions repository secret: `SIGNPATH_API_TOKEN`, belonging to a
  dedicated CI user with only needed Submit permissions.
- Repository variables: SignPath organization ID, project slug, signing
  policy slug (non-secret).
- Owner enables MFA on GitHub and SignPath; token rotation and revocation
  procedure; never print secrets in logs; never commit certificates/keys.
- SignPath private key never leaves SignPath's HSM; no local signing keys.

**Verification commands (PowerShell)**

```powershell
Get-AuthenticodeSignature .\DeskCompy-Setup.exe |
  Format-List Status, StatusMessage, SignerCertificate, TimeStamperCertificate

# After extracting the portable ZIP:
Get-AuthenticodeSignature .\DeskCompy\DeskCompy.exe |
  Format-List Status, SignerCertificate

Get-FileHash .\DeskCompy-Setup.exe -Algorithm SHA256
Get-FileHash .\DeskCompy-Portable.zip -Algorithm SHA256
# Compare with SHA256SUMS.txt

(Get-Item .\DeskCompy\DeskCompy.exe).VersionInfo |
  Format-List ProductName, ProductVersion, FileVersion
```

Expected: `Status` is `Valid`, signer is SignPath Foundation, a timestamp is
present, version metadata matches the release, and hashes match. A valid
signature establishes the publisher but SmartScreen reputation can still take
time to build.

**Release and rollback procedure**

- Test signed artifacts on a clean Windows 10/11 VM; confirm installer,
  portable launch, uninstall, tray, start-up, media, backup/restore, and no
  unsigned artifact is published under a signed release.
- Publish only after owner approval. Keep previous signed release available
  for rollback; if a problem is found, do not overwrite the published binary
  with a different file under the same version. Publish a new patch version
  with a new signed build, or withdraw/clearly mark the bad release and
  document the reason. Roll back website download links to the previous
  signed release. SignPath requests remain auditable.

**User installation experience**

- Download Setup EXE from GitHub Releases/website. UAC prompt shows
  `SignPath Foundation` as publisher; SmartScreen may warn initially until
  reputation builds. Per-user install, no administrator prompt; optional
  desktop shortcut; starts after install; uninstaller leaves settings in
  `%APPDATA%`. Portable users extract the ZIP and run the signed EXE; no
  installer.

### Architecture B — Microsoft Store MSIX distribution (if eligible and compatible)

**Build process**

1. After owner approval and MSIX compatibility changes, add a separate,
   opt-in Store packaging job/workflow (do not activate it during this
   preparation; do not replace the existing release workflow). It builds the
   PyInstaller onedir app, adds Store manifest/logos, and creates the MSIX
   with Windows SDK `makeappx` or MSIX Packaging Tool.
2. Modify packaged behaviour in code: use `windows.startupTask` instead of
   HKCU Run; handle AppData virtualization/migration decision; adjust default
   backup folder and update link; add privacy/licence files.
3. For local testing only, sign the test MSIX with a local development
   certificate matching the Partner Center publisher identity; never
   distribute that test package. For Store submission, upload the package to
   Partner Center; Microsoft re-signs the certified package.

**Artifact structure**

- Store MSIX x64 package (e.g. `DeskCompy-<version>.msix`) with:
  - `AppxManifest.xml` with Partner Center `Identity Name`, `Publisher`,
    `PublisherDisplayName`, four-part version `1.6.2.0` for this release;
    `runFullTrust` capability; `uap10:RuntimeBehavior="packagedClassicApp"`,
    `uap10:TrustLevel="mediumIL"`; `Executable="DeskCompy.exe"`,
    `EntryPoint="Windows.FullTrustApplication"`; startupTask extension;
    package logos and app icon; supported OS/device family.
  - App files: `DeskCompy.exe`, `_internal/**`, `assets/**`, licence and
    privacy files.
- Store package is a separate artifact from GitHub `DeskCompy-Setup.exe` and
  `DeskCompy-Portable.zip`.

**Signing process**

- Microsoft Store signs the MSIX after certification; Microsoft manages the
  signing key. Owner does not receive or handle a Store signing key.
- A local development certificate is used only for local sideload testing
  and is not a distribution certificate.
- Store signing does not apply to any EXE/MSI or GitHub download.

**Approval process**

- Owner creates and verifies the Individual or Company account, accepts
  Partner Center agreements, reserves the app name, completes the Store
  listing (including privacy policy URL and age rating), and submits the MSIX
  for certification. Store certification runs security scan, Windows App
  Certification Kit technical checks, and content compliance; this can take
  up to three business days.
- Every update is a new Owner-approved Store submission with a higher
  four-part version. Restricted capability `runFullTrust` must be justified
  in the submission.
- The Store listing must state that the app does not collect telemetry or
  transmit data, and disclose local GSMTC/media access and global input
  cadence detection.

**Credential and secret management**

- Owner holds the Microsoft account/Partner Center credentials and MFA;
  Company accounts may use Entra ID roles. No production signing key or
  certificate is stored in GitHub or the repo.
- If using the Microsoft Store Developer CLI for updates, it requires an
  Entra ID tenant and owner-managed Entra credentials (optional; manual
  Partner Center submission needs only the account).

**Verification commands**

```powershell
# On a clean test VM after local test install (test certificate trusted only on that VM):
Get-AppxPackage -Name "<PartnerCenterIdentityName>" |
  Select-Object Name, Version, Publisher, SignatureKind, InstallLocation
Get-AppxPackageManifest -Package "<PartnerCenterIdentityName>"
# For a Store-installed package, SignatureKind should be Store; verify the exe signature path:
$pkg = Get-AppxPackage -Name "<PartnerCenterIdentityName>"
Get-AuthenticodeSignature (Join-Path $pkg.InstallLocation "DeskCompy.exe") |
  Format-List Status, SignerCertificate
```

Run the Windows App Certification Kit on the clean test VM and test launch,
tray, start-up, media, backup/restore, migration, update, and uninstall.

**Release and rollback procedure**

- Release: submit new version in Partner Center, wait for certification,
  verify Store listing and install on a clean VM, then make available.
- Rollback: Store does not downgrade an installed package; to fix a bad
  release, publish a higher-version fixed submission (new certification).
  You can stop new acquisitions/update the listing, and keep the signed
  GitHub/website direct-release channel available as a fallback, while making
  clear that the two channels have separate installs and data/migration steps.
  Test rollback/forward-fix on a synthetic profile before relying on it.

**User installation experience**

- User finds DeskCompy in Microsoft Store, clicks Get/Install, no SmartScreen
  prompt (Microsoft states Store MSIX re-signing avoids SmartScreen warnings;
  UAC does not appear for per-user Store install). App installs per-user to
  the package store, adds a Start-menu entry, updates through the Store, and
  is uninstalled through Windows Settings/Store. Uninstall removes package
  files and any virtualized app data, so users must export a backup first if
  they want to keep settings/custom buddies. Existing 1.6.1 users should
  export a backup, uninstall 1.6.1 (or turn off its startup entry), install
  the Store version, and restore the backup.

## 9. Required owner actions

1. Confirm whether DeskCompy distribution is personal/hobby/non-commercial
   or related to a business, trade or profession; decide Store account type
   accordingly (Individual cannot be changed to Company later).
2. Decide the licensing position for the distributed binary containing
   PyQt6/Qt (notices, licence texts, source offer, or other arrangement);
   review with qualified advice if needed. Do not assume the MIT repo licence
   covers bundled GPLv3/LGPLv3 components.
3. Review and send the SignPath enquiry (section 3); do not submit an
   application until the licensing answer is clear. Confirm the current
   SignPath contact route before sending.
4. If proceeding with SignPath: implement license/notices and Code signing
   policy section (exact required wording, roles, privacy policy) only after
   owner approval; add version metadata to `DeskCompy.exe`; create SignPath
   project/policies; enable MFA; define Author/Reviewer/Approver roles; add
   `SIGNPATH_API_TOKEN` and organization/project/policy variables; prepare a
   reviewed signing workflow change; approve each release request.
5. If proceeding with the Store: verify India is available in the new
   onboarding flow, complete identity/business verification personally,
   choose Individual vs Company correctly, reserve the app name, prepare Store
   logos/screenshots and a public privacy policy URL, decide free/paid status,
   approve MSIX code/manifest changes and prototype on a clean test machine,
   then submit from Partner Center.
6. Keep the current 1.6.2 unsigned RC untouched and clearly labelled; do not
   publish new release assets or change website signing text until a valid
   signed artifact actually exists.
7. For Store migration: document backup-first migration and uninstall data
   behaviour for existing 1.6.1 users.
8. Never commit certificates, keys, tokens or credentials; keep production
   signing keys out of AI-agent hands and out of the repository.

## 10. Files created or modified

- Created: `docs/signing-feasibility.md` (this document).
- Modified existing repository files: **none**.
- Git commits/tags/pushes/releases: **none**.
- SignPath/Microsoft Store applications or purchases: **none sent/made**.
- Signing workflows activated or production artifacts signed: **none**.
- Local RC files `rc/DeskCompy-1.6.2-unsigned/*`: **untouched** (hashes
  recorded in section 1).
- Real `%APPDATA%\DeskCompy` user data: **not touched**.
- MSIX prototype: **not built** (Windows SDK `makeappx` not available on
  PATH; prototype remains optional and must be reversible).

## 11. Outstanding risks and unresolved questions

1. **SignPath licence interpretation is unknown.** A literal reading of
   "without commercial dual-licensing for all components" could reject the
   bundled PyQt6/Qt; only SignPath can clarify. No free direct-EXE signing
   route exists if they decline.
2. **GPLv3/LGPLv3 compliance is unverified.** The distributed build has no
   third-party licence/notice files and the repository's MIT licence does not
   restate PyQt6/Qt obligations. This is a licensing risk independent of
   signing; no legal conclusion is made here.
3. **SignPath reputation criterion.** SignPath requires a "certain verifiable
   reputation" for executable downloads and can decline small projects even
   if license conditions are met. Application is not an entitlement.
4. **PE metadata and uninstaller.** `DeskCompy.exe` has empty version
   metadata; SignPath requires enforced Product Name/Product Version
   metadata. Inno Setup's generated uninstaller stub is not currently signed,
   and SignPath signing of it is not designed or confirmed.
5. **Store region availability.** Current official pages do not publish a
   specific India country list; onboarding is location-dependent and
   community reports show country-list gaps. Confirm with Indian details at
   sign-up or support.
6. **Account-type commitment.** Individual accounts cannot later become
   Company accounts. Commercial or business-connected distribution requires
   Company verification (D-U-N-S/business documents, work-domain email,
   manual review).
7. **MSIX data behavior conflict in Microsoft docs.** One current Microsoft
   page says AppData writes are redirected for virtualized apps and removed
   on uninstall; another says full-trust apps pass AppData writes through.
   Actual behavior for a DeskCompy MSIX must be tested on a clean VM. Existing
   1.6.1 settings/custom buddies/backups and the "uninstall keeps settings"
   promise are at risk. `unvirtualizedResources` is a restricted capability
   requiring Store justification.
8. **MSIX runtime integration unverified.** StartupTask (needs a new API
   dependency), tray, GSMTC, Edge/Spotify sessions, floating player, custom
   buddies, PDH/NVML, and global input hooks all need clean packaged testing.
   Store security review may question global input hooks and GSMTC media
   access even though DeskCompy keeps data in memory.
9. **Minimum OS version.** Using `uap10` package attributes requires Windows
   10 build 19041 or later; this may raise the minimum supported OS relative
   to the current installer (`MinVersion=10.0`). Verify whether Windows 10
   versions before 2004 need to stay supported.
10. **Store updates/uninstall.** Store updates cannot be rolled back to a lower
    version; uninstall may remove virtualized settings/backups; the Store
    package has a separate identity and cannot upgrade the existing Inno
    installation in place.
11. **SmartScreen and publisher name.** SignPath signing uses the SignPath
    Foundation certificate and publisher name, not the owner's personal name.
    SmartScreen warning reputation builds over time even after signing; Smart
    App Control is separate. Signing is not guaranteed to remove every warning.
12. **Direct EXE limitation.** Store signing does not sign the website/GitHub
    installer or portable EXE. Microsoft Artifact Signing is not a zero-cost
    India route; no free public direct-EXE signing route is established if
    SignPath declines.
13. **Local vs CI build differences.** This audit used the local Python 3.10
    build; CI uses Python 3.12. Re-run the dependency audit on the exact
    CI-built artifact before signing. The release workflow also builds a ZIP
    and installer; any signing change must be reviewed and activated only
    with owner approval.

## 12. Sources

- SignPath Foundation: <https://signpath.org/>, <https://signpath.org/terms>,
  <https://signpath.org/apply>
- SignPath docs: projects, users, origin verification, trusted GitHub build
  system, artifact configuration, build-system integration
  (<https://docs.signpath.io/>)
- Microsoft Learn: "Steps to open a developer account"
  (<https://learn.microsoft.com/en-us/windows/apps/publish/partner-center/open-a-developer-account>)
- Microsoft Learn: "Set up your Microsoft Store developer account early"
  (<https://learn.microsoft.com/en-us/windows/apps/publish/prepare-developer-account>)
- Microsoft Learn: "Get started with Microsoft Store"
  (<https://learn.microsoft.com/en-us/windows/apps/publish/get-started>)
- Microsoft Learn: "Microsoft Store readiness checklist for MSIX apps"
  (<https://learn.microsoft.com/en-us/windows/apps/publish/store-readiness-checklist>)
- Microsoft Learn: "Microsoft Store Policies" version 7.20
  (<https://learn.microsoft.com/en-us/windows/apps/publish/store-policies>),
  including policy 10.14 Account Type and 10.2.9 EXE/MSI installer path
- Microsoft Learn: "Code signing options for Windows app developers"
  (<https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options>)
- Microsoft Learn: "Understanding how packaged desktop apps run on Windows"
  (<https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-behind-the-scenes>)
- Microsoft Learn: "Flexible virtualization"
  (<https://learn.microsoft.com/en-us/windows/msix/desktop/flexible-virtualization>)
- Microsoft Learn: "MSIX containerization overview"
  (<https://learn.microsoft.com/en-us/windows/msix/msix-containerization-overview>)
- Microsoft Learn: "Integrate your desktop app with Windows using packaging
  extensions"
  (<https://learn.microsoft.com/en-us/windows/apps/desktop/modernize/desktop-to-uwp-extensions>)
- Microsoft Store developer site: <https://storedeveloper.microsoft.com/>
