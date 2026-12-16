# DeskCompy 1.6.2 — security, privacy and quality audit

Scope: the local 1.6.2 release candidate (App Environments consolidation,
Feedback & Support, Backup & Restore, performance indicators, packaging, docs,
and the opt-in update checker). No network service, account, telemetry or
automatic update mechanism was added. The only network request is the
user-triggered update check in `update_check.py`: one HTTPS GET to GitHub's
public latest-release API with a plain User-Agent.

## Reviewed areas and findings

- **Dependencies and pinning**: PyQt6 (<7), pynput, psutil (new, >=5.9,<8,
  Windows-only), PyWinRT 3.2.1 packages pinned exactly. psutil is used only for
  local CPU/RAM readings; without it those metrics show `n/a`. PyInstaller is
  optional/build-only. Dependabot still watches pip and GitHub Actions.
- **PyInstaller packaging**: WinRT modules/binaries explicitly collected; build
  guard fails if PyWinRT is missing. UPX stays off and the layout stays onedir.
  New pure modules are imported statically by `ui_engine.py`/`settings_store.py`
  so they are included. The spec keeps `LICENSE` and `THIRD_PARTY_NOTICES.md`
  beside `DeskCompy.exe` and inside `_internal`.
- **File access and permissions**: new writes are only the user-chosen backup
  file, automatic backup files in the chosen/default backups folder,
  `settings.json`, and restored custom buddy files under the existing buddies
  folder. All writes use unique temp files with atomic replace and never follow
  links/junctions, including the buddies root on restore. No administrator
  rights are requested (installer still `PrivilegesRequired=lowest`).
- **External URLs and update check**: fixed `https://github.com/akhi-mohammmed-o7/DeskCompy/...`
  links and one optional `mailto:` built only from an owner-configured address
  are opened with `QDesktopServices.openUrl` in the user's browser/mail app.
  In addition, opening **Check for updates** makes one HTTPS GET request to
  `https://api.github.com/repos/akhi-mohammmed-o7/DeskCompy/releases/latest`
  on a `QThreadPool` worker thread with a 15-second timeout so the dialog stays
  responsive. The request carries only a plain
  `DeskCompy/1.6.2 (Windows; update checker)` User-Agent. The 512 KB-capped
  JSON response is parsed as untrusted input, display fields are length-capped,
  asset links are limited to `https://github.com/`, and nothing is downloaded
  or installed by the app. Offline, timeout, rate-limit and malformed-response
  cases are tested and show a clear message.
- **Feedback flow**: public links point to GitHub issue forms; private option
  is disabled unless `PRIVATE_FEEDBACK_EMAIL` is valid; no body/attachments are
  prefilled; `Copy app info` copies only app version and OS version. No
  credentials, tokens or API keys exist in the feature. Issue templates contain
  privacy reminders and no personal-data requests.
- **Backup import/export**: untrusted input handling covered in
  `backup.py` — 8 MB file cap, strict JSON with NaN/Infinity rejected, format
  marker and version gate (future versions rejected), slug regex for buddy
  folders (built-in names rejected), strict art filename regex
  (`name.ext`, png/jpg/jpeg/webp only), per-file 4 MB / total 16 MB / 24 files
  caps, base64 validated, no archive extraction (plain JSON, so no zip-slip),
  no code execution, symlink refusal, pre-restore safety backup, rollback on
  write or verification failure. Manual export refuses silent overwrite.
  Restore validates settings with the same `settings_from_raw` used for
  `settings.json`. Replacing a custom buddy removes stale art files from the
  previous version. Unearned Wardrobe accessories are dropped on restore.
- **Machine-specific settings**: window/widget positions, `launch_at_start`,
  water reminder timestamp, `backup_dir`, `last_backup` are excluded from
  backups and kept on restore.
- **Logging and diagnostics**: new log lines contain only counts, metric
  names, file names (not full paths) and short errors. No media metadata,
  no settings contents, no backup data, no song titles. Backup errors show the
  user-facing message only. The Feedback dialog never reads or logs files.
- **Settings storage**: schema version 4, all new fields validated and bounded
  (`perf_metrics` capped at 2 known keys; `backup_keep` 1–50;
  `backup_dir` cleaned/length-capped; `last_backup` finite/range-checked).
  Atomic save path unchanged.
- **Background threads / timers**: the update check uses one short-lived pool
  worker per user-triggered check; performance sampling runs on a Qt timer only
  while metrics are selected (1.5 s); the backup check timer runs every 30 min
  plus one delayed startup check, and only acts when automatic backup is due.
  All Qt timers stop in `shutdown()`; native PDH/NVML handles close on exit.
  The existing single WinRT worker thread is unchanged.
- **Performance monitoring**: local-only, no telemetry, no hardware IDs
  collected, no data written to disk or logs. Malformed/unsupported readings
  become `n/a`; exceptions are contained. PDH and NVML ctypes calls use
  explicit argtypes/restype; no shell or subprocess is invoked. CPU temperature
  falls back to any reported psutil sensor group.
- **Installer**: Inno Setup script unchanged except the 1.6.2 version default;
  per-user install, no elevation requirement, settings preserved on uninstall.
- **Bundled binaries and licences**: existing bundled components unchanged
  (PyQt6/Qt, PyInstaller bootloader, pynput, PyWinRT, and now psutil BSD-3).
  **Open licensing risk**: PyQt6/Qt are GPL v3/commercial (Qt LGPL/GPL/
  commercial); the repository's MIT license does not replace those terms for
  distributed binaries. This is flagged for the owner in `docs/signing.md` and
  `docs/THIRD_PARTY_NOTICES.md` and is not changed here.

## Distribution completeness checks

- `LICENSE` (MIT) and `THIRD_PARTY_NOTICES.md` are bundled beside
  `DeskCompy.exe` in `dist/DeskCompy`, in the installer payload and at the
  root of `DeskCompy-Portable.zip`, and also inside `_internal`.
- `THIRD_PARTY_NOTICES.md` lists the bundled components and flags the
  unresolved PyQt6/Qt licensing question; full licence texts for every bundled
  component are still not included.
- The portable ZIP uses forward-slash entry names with `DeskCompy.exe`,
  `LICENSE` and `THIRD_PARTY_NOTICES.md` at the archive root.
- The portable ZIP bundles the full Qt plugin set (15 plugins) and Qt
  translations (99 files). This matches the PyQt6 onedir build; it is larger
  than a minimal English-only companion build would need, but it is not a
  security issue.

## PE metadata

- The packaged `DeskCompy.exe` reports FileVersion `1.6.2`, ProductVersion
  `1.6.2`, ProductName `DeskCompy`, FileDescription `DeskCompy` and CompanyName
  `DeskCompy`.
- The Inno Setup installer reports ProductVersion `1.6.2` and ProductName
  `DeskCompy`.
- Both are unsigned (`Get-AuthenticodeSignature` reports `NotSigned`).

## Resolved during this pass

- Fixed packaging of the licence/notice data files (they were previously
  copied into folders named after the files) and added top-level copies of
  `LICENSE` and `THIRD_PARTY_NOTICES.md` beside `DeskCompy.exe`; the existing
  PE version metadata was verified on the rebuilt executable and installer.
- Rebuilt the portable ZIP with the application files at the archive root.
- Removed stale custom-buddy art when a backup replaces a buddy's files.
- Fixed signal handlers on short-lived dialogs/panels that could outlive the
  widget, and restored sprite/icon/water/chatter/activity refresh after a
  restore.
- Fixed the CPU-temperature sensor fallback and added explicit NVML ctypes
  signatures.

## Checks run

- `python -m compileall -q ...` passed for application modules, `integrations`
  and `tests`.
- Full headless unit suite: **198 tests passed** on Python 3.10.11, Windows,
  `QT_QPA_PLATFORM=offscreen`. The earlier 192-test suite also passed on
  Python 3.13.3; CI covers 3.10 and 3.13.
- Headless smoke check of `CompanionWindow`, `IntegrationManagerDialog`,
  `MusicPanel` and `MusicWidget` passed.
- Packaged build: PyInstaller 6.22.3 onedir build succeeded; frozen
  `DeskCompy.exe` started, acquired the GSMTC session manager and entered the
  event loop in an isolated temporary `APPDATA` with offscreen Qt.
- Installer and portable ZIP built from the final source tree; PE metadata,
  archive layout, licence/notice files, Qt DLL versions (6.12.0.0), WinRT and
  psutil binaries, and SHA-256 checksums verified.
- Workflow and issue-form YAML parsed successfully; tag/version check and
  existing-release handling added to the release workflow.
- `git status` shows only intended local files; no commit, tag move, push,
  release, Pages deployment, signing or secret change was made.

## Remaining risks

1. **Unsigned binaries** (SmartScreen / Smart App Control warnings). Signing
   investigation is documented; no certificate or approval exists yet.
2. **PyQt6 dual licensing** vs SignPath Foundation terms and general binary
   distribution obligations; needs owner decision.
3. **Git tag mismatch**: remote and local tag `v1.6.2` still point to the old
   preparation commit `6829f1d`; moving/re-creating the tag is an owner action.
4. **Installer install/uninstall** was not executed locally because an older
   DeskCompy is installed at `%LOCALAPPDATA%\Programs\DeskCompy` and running
   the installer would modify the existing installation and HKCU uninstall
   entry. Manual verification on a test profile/machine is still needed.
5. **Cross-device restore** was tested between separate data folders on one
   machine, not on two physical PCs.
6. **AMD/Intel GPU counters and CPU temperature** are untested on real AMD/
   Intel hardware/Windows sensor setups; they degrade to `n/a`.
7. **Private feedback** and **GitHub Discussions** depend on owner actions
   (verified contact address; enabling Discussions).
8. **Release workflow build** runs on Python 3.12 while local verification used
   Python 3.10.11; PyPI lists cp312 win_amd64 wheels for the pinned PyWinRT
   3.2.1 packages, but the first CI build still must be run and checked.
9. `psutil` adds a build/runtime dependency for CPU/RAM; the app degrades
   gracefully without it.
