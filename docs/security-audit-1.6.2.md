# DeskCompy 1.6.2 — security, privacy and quality audit

Scope: changes prepared for the local 1.6.2 release candidate (App
Environments consolidation, Feedback & Support, Backup & Restore, performance
indicators, packaging, docs). No network service, account, telemetry or
auto-update mechanism was added.

## Reviewed areas and findings

- **Dependencies and pinning**: PyQt6 (<7), pynput, psutil (new, >=5.9,<8,
  Windows-only), PyWinRT 3.2.1 packages pinned exactly. psutil is used only for
  local CPU/RAM readings; without it those metrics show `n/a`. PyInstaller is
  optional/build-only. Dependabot still watches pip and GitHub Actions.
- **PyInstaller packaging**: WinRT modules/binaries explicitly collected; build
  guard fails if PyWinRT is missing. No changes to UPX (off) or onedir layout.
  New pure modules are imported statically by `ui_engine.py`/`settings_store.py`
  so they are included.
- **File access and permissions**: new writes are only the user-chosen backup
  file, automatic backup files in the chosen/default backups folder,
  `settings.json`, and restored custom buddy files under the existing buddies
  folder. All writes use unique temp files with atomic replace and never follow
  links/junctions. No administrator rights are requested (installer still
  `PrivilegesRequired=lowest`).
- **External URLs**: new URLs are fixed `https://github.com/akhi-mohammmed-o7/DeskCompy/...`
  links and one optional `mailto:` built only from an owner-configured address.
  They are opened with `QDesktopServices.openUrl` in the user's browser/mail
  app; the app makes no HTTP request itself.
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
  `settings.json`. Unearned Wardrobe accessories are dropped on restore.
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
- **Background threads / timers**: no new thread or process. Performance
  sampling runs on a Qt timer only while metrics are selected (1.5 s); the
  backup check timer runs every 30 min plus one delayed startup check, and
  only acts when automatic backup is due. Both stop in `shutdown()`; native
  PDH/NVML handles close on exit. The existing single WinRT worker thread is
  unchanged.
- **Performance monitoring**: local-only, no telemetry, no hardware IDs
  collected, no data written to disk or logs. Malformed/unsupported readings
  become `n/a`; exceptions are contained. ctypes calls use explicit
  argtypes/restype; no shell or subprocess is invoked.
- **Installer**: Inno Setup script unchanged except the 1.6.2 version default;
  per-user install, no elevation requirement, settings preserved on uninstall.
- **Bundled binaries and licences**: existing bundled components unchanged
  (PyQt6/Qt, PyInstaller bootloader, pynput, PyWinRT, and now psutil BSD-3).
  **Open licensing risk**: PyQt6/Qt are GPL v3/commercial (Qt LGPL/GPL/
  commercial); the repository's MIT license does not replace those terms for
  distributed binaries. This is flagged for the owner in `docs/signing.md` and
  is not changed here.

## Distribution completeness checks

- The project `LICENSE` (MIT) is present in the repository but is **not bundled** in the portable ZIP or the packaged build.
- No third-party licence or notice file is bundled in the portable ZIP or the packaged build. The distribution therefore does not currently include any on-disk notice covering the bundled PyQt6/Qt, PyQt6-sip, pynput, psutil, OpenSSL, VC runtime or Windows API-set DLLs.
- The portable ZIP does include `DeskCompy/_internal/assets/PLACE_IMAGES_HERE.txt`, which documents the post-install asset override folder.
- The portable ZIP bundles a full set of Qt translations (`qt_*.qm`, `qt_help_*.qm`) and Qt plugins. This matches the current PyQt6 onedir build; it is larger than a minimal English-only companion build would need, but it is not a security issue.

## PE metadata

- The packaged `DeskCompy.exe` currently carries **no PE version/product metadata**: `FileVersion`, `ProductVersion`, `ProductName`, `FileDescription`, `CompanyName` and `LegalCopyright` are all empty.
- The Inno Setup installer already targets `AppVersion=1.6.2` and `AppPublisher=DeskCompy`, so the installer metadata is consistent with the intended release version, but the executable itself does not reflect that.

## Recommended release-readiness fixes (documentation/configuration only)

- Set consistent `ProductName=DeskCompy` and `ProductVersion=1.6.2` (and related fields) on the packaged executable in `deskcompy.spec`, so the portable executable carries the same identity the installer already claims.
- Bundle the project `LICENSE` and a third-party notices file in the distribution. The notices file should list the bundled components and their known licence metadata where established, and should explicitly flag that PyQt6/Qt licensing and the Windows WinRT projection licensing are **not resolved** in this document.

## Checks run

- Full headless unit suite including new backup, feedback and performance
  tests; compile check; packaged build + smoke run (log shows window shown and
  clean startup); installer and portable ZIP built; SHA-256 checksums written
  after final binaries.
- `git status` shows only intended local files; no commit, tag, push, release,
  Pages deployment or secret changes.

## Remaining risks

1. **Unsigned binaries** (SmartScreen / Smart App Control warnings). Signing
   investigation is documented; no certificate or approval exists yet.
2. **PyQt6 dual licensing** vs SignPath Foundation terms and general binary
   distribution obligations; needs owner decision.
3. **Cross-device restore** was tested between separate data folders on one
   machine, not on two physical PCs.
4. **AMD/Intel GPU counters and CPU temperature** are untested on real AMD/
   Intel hardware/Windows sensor setups; they degrade to `n/a`.
5. **Private feedback** and **GitHub Discussions** depend on owner actions
   (verified contact address; enabling Discussions).
6. **Python 3.13** unit tests pass after installing PyQt6 and PyWinRT 3.2.1
   in the 3.13 interpreter; the packaged build was produced with Python 3.10,
   and no real-hardware live Music/manual checks were done on 3.13.
7. `psutil` adds a build/runtime dependency for CPU/RAM; the app degrades
   gracefully without it.
