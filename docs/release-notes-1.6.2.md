# DeskCompy 1.6.2 — release notes (local release candidate)

DeskCompy 1.6.2 is prepared locally as an **unsigned release candidate** for
owner review. Most 1.6.2 feature source files and the final fixes are still
uncommitted in the working tree. The remote tag `v1.6.2` points to the older
commit `6829f1d`; there is no public GitHub release for 1.6.2, and the public
`releases/latest` release is still 1.6.1. Final publication is pending owner
commit/tag reconciliation and approval.

## What's new

### App Environments & Integrations (consolidated)
- **Music environment** with Windows GSMTC media-session discovery through
  PyWinRT 3.2.1: track title, artist, album, player-supplied artwork, playback
  state and capability-aware play/pause, previous and next.
- **Automatic and manual session selection**: automatic follows Windows'
  current session (with application priority); a manual choice waits for the
  chosen player instead of switching. Manual selection also works with
  automatic detection turned off.
- **Music panel (Now playing…)** and optional **floating player** widget with
  saved position. Controls stay disabled when the player does not advertise
  them.
- **Integration Manager** (Music ▸ Integrations…) and **settings schema 4**
  migration; Study, Gaming, Development/Work and Entertainment are shown as
  planned, never as working.
- **Buddy groove** animation while Music is primary; focus always wins, and
  Activity Pin is unchanged.
- **Packaging fixes**: PyWinRT is required in the Windows build environment,
  PyInstaller explicitly collects WinRT modules/binaries with a build guard
  that fails with an actionable message if they are missing, and the packaged
  build (not just source) was verified with an Edge (YouTube) session and a
  Spotify desktop session on the development machine. See
  [integrations.md](integrations.md).

### Backup & Restore
- **Export Backup** creates one portable, versioned
  `.deskcompy-backup` file (UTF-8 JSON). It covers your real saved data:
  focus log, streaks, session counts and minutes, Wardrobe unlocks and
  equipped accessory, glimmer history, preferences, and custom buddies with
  their art.
- **Restore Backup** validates the file, shows a summary preview, warns that
  current data will be replaced, saves a safety backup of current data first,
  merges/replaces custom buddies by folder name (keeping unrelated ones), and
  rolls back on failure.
- **Optional automatic backup** once a day into
  `%APPDATA%\DeskCompy\backups` (or a chosen folder), keeping the newest 5
  copies by default (configurable 1–50). Failures are quiet and retried
  later.
- Machine-local settings (window/player positions, start-with-Windows, backup
  folder, last-backup time) are not restored.
- Untrusted-backup safeguards: 8 MB size cap, strict JSON, format/version
  checks, slug and file-name validation, bounded base64 art, no symlink
  following, atomic writes, no archive extraction.
- See [backup-and-restore.md](backup-and-restore.md).

### Feedback & Support
- New **Feedback & Support…** entry in the buddy and tray menu.
- Public **GitHub issue forms** for bug reports, feature requests and general
  feedback/complaints (`.github/ISSUE_TEMPLATE/`), plus a Discussions link.
- **Private feedback** option driven by an owner-configured address; it is
  disabled and clearly labelled until the owner sets a verified address.
- Clear consent text: DeskCompy sends nothing, attaches nothing, and offers
  only an optional "copy app info" (version and Windows version only).
- See [feedback.md](feedback.md).

### Customisable system performance indicators
- Up to **two** optional readings shown in the buddy's plate: CPU %, GPU %,
  RAM %, VRAM %, CPU temp °C, GPU temp °C.
- Selected under **Customize… → Performance indicators**; saved across
  restarts; selecting nothing leaves the interface unchanged.
- Local only: psutil for CPU/RAM, NVIDIA NVML when present, Windows PDH
  counters for GPU/VRAM fallback. Unavailable readings show `n/a`; no fake
  values, no telemetry, no network, no files written.
- Samples every 1.5 s only while metrics are selected and stops on exit.
- See [performance-indicators.md](performance-indicators.md).

### Version and compatibility
- Version set to **1.6.2** in `paths.py`, installer defaults, README and the
  website files (local only).
- Settings schema moved to version 4; older files load normally and receive
  defaults.
- Python 3.10, 3.12 and 3.13: the headless unit test suite now has **198
tests** and passed on Python 3.10.11 and Python 3.12.13 on Windows with PyQt6
and PyWinRT 3.2.1 installed. The earlier 192-test suite passed on Python
3.13.3; the new regression tests were not re-run on 3.13 locally. The release
build steps (PyInstaller, Inno Setup, portable ZIP, checksums) were also
simulated locally on Python 3.12.13 against the current source; the actual
GitHub Actions run is still pending. A Python 3.12 build was launched from an
isolated folder and detected a real Edge media session.
- **Opt-in update checker**: **Check for updates** now asks GitHub's public
  Releases API for the latest published stable release, compares versions,
  and shows the version, date, notes and installer link. It makes one HTTPS
  request only when opened, sends only a plain User-Agent, runs off the UI
  thread, never downloads or installs anything, and shows a clear message
  when offline or rate-limited.
- PyWinRT 3.2.1 remains pinned for Python 3.10+; without the optional packages
  the Music integration reports unavailable and everything else works.

### Packaging artifacts (local, unsigned)
- Rebuilt from the final working tree on 16 December 2026 and preserved in
  `release/DeskCompy-1.6.2-verified-unsigned/`:
  - `DeskCompy-Setup.exe` — 27,858,802 bytes —
    `F1128B3C26E0FDAAFB856F52D28B0FEA5B21CE542E813C3ED5817598810BDA4E`
  - `DeskCompy-Portable.zip` — 38,000,027 bytes —
    `0A3A793800CF5EAAC79BBD33A02EEFEA95D77012EAC9C84FF55EF5ABD5502C73`
  - `SHA256SUMS.txt` and `THIRD_PARTY_NOTICES.md` beside them.
- The portable ZIP has 222 entries with forward slashes and `DeskCompy.exe`,
  `LICENSE` and `THIRD_PARTY_NOTICES.md` at the archive root. The installer and
  packaged exe report version `1.6.2` and are unsigned.
- Installer testing in isolated directories (not a clean VM or user profile)
  passed: fresh install, launch, version 1.6.2, uninstall, upgrade over the
  public 1.6.1 installer with settings and custom-buddy preservation, and
  portable ZIP launch. The existing local install, its registry entry and the
  real `%APPDATA%\DeskCompy` data were preserved.
- Previous artifacts in `release/DeskCompy-1.6.2-unsigned/` and
  `rc/DeskCompy-1.6.2-unsigned/` were preserved untouched; the
  `release/DeskCompy-1.6.2-unsigned/` files are superseded and must not be
  published as final.
- **Publication state:** the remote annotated tag `v1.6.2` exists but points to
  the earlier preparation commit `6829f1d` (version still reads `1.6.1` there
  and `requirements.txt` lacks the WinRT packages). The GitHub Releases API
  lists only `v1.6.0` and `v1.6.1`; `releases/latest` points to `v1.6.1`.
  Publication is not complete and needs owner commit/tag reconciliation and
  approval.

## Known limitations
- The build is **not code-signed**. SmartScreen may warn on first run. See
  [signing.md](signing.md) for the SignPath Foundation eligibility assessment
  (MIT project, but bundled PyQt6 is dual-licensed GPL/commercial — unresolved)
  and paid alternatives (Microsoft Artifact Signing Public Trust is not
  available to India; Certum Open Source or a traditional OV certificate are
  the realistic options). No purchase was made and no signing workflow is
  active.
- GitHub Discussions is not known to be enabled; the Feedback dialog says the
  link may not open until the owner enables it.
- Private feedback is not active until the owner sets a verified contact
  address in `feedback.py`.
- AMD/Intel GPU utilization and VRAM rely on Windows PDH counters that were
  not testable on AMD/Intel hardware here; CPU temperature is unavailable on
  standard Windows without a sensor provider.
- Music: no dedicated app profiles are shipped yet (generic Windows session
  support only); seek/volume/playlist controls are not implemented.
- Study, Gaming, Development/Work and Entertainment environments remain
  planned.
