# DeskCompy 1.6.2 — Publication plan

Status: prepared for owner review. Not executed. The remote annotated tag
`v1.6.2` points to the older preparation commit `6829f1d`; there is no public
GitHub release for 1.6.2 (the Releases API lists only `v1.6.0` and `v1.6.1`),
and `releases/latest` still serves `v1.6.1`. Most 1.6.2 feature files and the
final fixes remain uncommitted locally. No commit, tag move, push, release
publication, or Pages deploy was performed for the current tree.

This plan describes how 1.6.2 would be published, assuming the owner approves.
It does not depend on code signing.

## What is ready now

- Final unsigned release artifacts, rebuilt from the current working tree and
  staged in `release/DeskCompy-1.6.2-verified-unsigned/`:
  - `DeskCompy-Setup.exe` — 27,858,802 bytes —
    `F1128B3C26E0FDAAFB856F52D28B0FEA5B21CE542E813C3ED5817598810BDA4E`
  - `DeskCompy-Portable.zip` — 38,000,027 bytes —
    `0A3A793800CF5EAAC79BBD33A02EEFEA95D77012EAC9C84FF55EF5ABD5502C73`
  - `SHA256SUMS.txt` and `THIRD_PARTY_NOTICES.md`
- Verified independently:
  - `DeskCompy.exe` reports FileVersion/ProductVersion `1.6.2`; installer
    reports ProductVersion `1.6.2`; both are `NotSigned`.
  - Portable ZIP has 222 entries with forward slashes and top-level
    `DeskCompy.exe`, `LICENSE`, `THIRD_PARTY_NOTICES.md`.
  - Packaged build contains WinRT/psutil binaries, Qt 6.12.0 DLLs, 15 Qt
    plugins and 99 translations; frozen startup smoke run passed with GSMTC
    manager acquired in an isolated temp `APPDATA`.
  - `SHA256SUMS.txt` lines match both binaries and the copies in `dist/`.
- Full automated test suite passed: **198 tests** on Python 3.10.11 and
  Python 3.12.10, offscreen (including new regression tests for restore,
  media/artwork cache, sysmon, backup and update checker).
- Release build steps were simulated locally on Python 3.12.10 (PyInstaller,
  Inno Setup, portable ZIP, SHA-256, packaged Edge GSMTC check). The actual
  GitHub Actions run still needs an owner-approved push/tag.
- Superseded artifacts in `release/DeskCompy-1.6.2-unsigned/` and older RC
  artifacts in `rc/DeskCompy-1.6.2-unsigned/` were preserved untouched. Do not
  publish the old `release/DeskCompy-1.6.2-unsigned/` files: they were built
  before the update checker and the latest fixes.
- Installer fresh install, launch, uninstall, upgrade from public 1.6.1 and
  portable launch passed in isolated temporary directories. The existing
  local install at `%LOCALAPPDATA%\Programs\DeskCompy`, its HKCU uninstall
  entry and real `%APPDATA%\DeskCompy` data were not changed. This was not a
  clean VM or clean Windows profile.

## What changed to make this release

- Build/packaging:
  - `deskcompy.spec` embeds Windows version metadata (`ProductName=DeskCompy`,
    `FileVersion=1.6.2`, `ProductVersion=1.6.2`) and bundles `LICENSE` and
    `docs/THIRD_PARTY_NOTICES.md` beside `DeskCompy.exe` and in `_internal`.
  - Release workflow now checks the tag matches `paths.VERSION`, builds the
    portable ZIP with forward-slash root entries via Python `zipfile`, and
    updates an existing release's title/notes/assets when re-run.
  - `ci.yml` compiles `autostart.py` and `update_check.py` too.
- Application fixes: restore refresh for sprites/icon/water/chatter/activity,
  signal-handler lifetime fixes in integrations dialogs/panels, session-aware
  artwork cache keys, CPU temperature sensor fallback, explicit NVML ctypes
  signatures and input hardening, backup restore link refusal/stale-art
  cleanup, update-checker User-Agent version and display-field caps.
- Documentation: updated notices, security audit, release notes, manual testing
  checklist, integration schema note, README test count, and website wording
  so it does not claim unpublished 1.6.2 is already public.
- No secrets, keys, signing config, or remote changes were added.

## Proposed commit content

This is a plan, not a command. If approved, the commit would include the
existing 1.6.2 feature files and fixes (application modules, `integrations/`,
tests, docs, workflows, installer/spec metadata), plus either the new
`release/DeskCompy-1.6.2-verified-unsigned/` artifacts or the CI-built
artifacts produced from the final tagged commit. Prefer publishing the
CI-built artifacts from the tagged commit; the local files are the verified
reference. Do not include superseded `release/DeskCompy-1.6.2-unsigned/`
files as final assets.

Do not commit, push, move tags, release, or deploy any of this until the owner
approves.

## Required owner Git/tag actions before running the release workflow

1. Commit the final 1.6.2 source, tests, docs, workflows, and metadata on
   `main`.
2. Reconcile tag `v1.6.2`: it currently points to old commit `6829f1d`. Move
   it to the final commit only with explicit owner approval, or use a new tag.
   The release workflow now fails if the tag does not match `paths.VERSION`.
3. Push `main` and the reconciled tag.
4. Watch the `Release` workflow. It will build from the tagged commit, create
   the GitHub release (none exists publicly today), attach assets, and update
   the release notes/title if an existing release is found.
5. Website: `docs/index.html` currently says the latest public release is
   1.6.1 and labels the Music, Backup & Restore, and performance cards as
   “in 1.6.2”. After 1.6.2 is public, update those labels to 1.6.2 and confirm
   `releases/latest/...` links resolve to 1.6.2.

## GitHub release

- Title: `DeskCompy v1.6.2 — New Features & Improvements` (as generated by the
  workflow from the tag name).
- Type: official release, not a pre-release.
- Notes come from the workflow's `dist/RELEASE_NOTES.txt`: what's new, install,
  upgrade, unsigned warning, SHA-256 verification, notices and signing status.
- Assets attached by the workflow:
  - `DeskCompy-Setup.exe`
  - `DeskCompy-Portable.zip`
  - `SHA256SUMS.txt`
  - `THIRD_PARTY_NOTICES.md`
  - `RELEASE_NOTES.txt`
- Do not attach RC or superseded `release/DeskCompy-1.6.2-unsigned/` assets.

## Installation and upgrade instructions

- Installer: run `DeskCompy-Setup.exe`. Per-user install, no administrator
  prompt.
- Portable: unzip `DeskCompy-Portable.zip` and run `DeskCompy.exe`.
- Upgrade from 1.6.1: the installer overwrites program files but keeps
  `%APPDATA%\DeskCompy`, so buddy, streak, wardrobe, settings and custom
  buddies are preserved. Backup before upgrading is still recommended.
- Settings schema is version 4; older settings files load and receive
  defaults.

## Final publication checklist

- [ ] Owner reviews the final artifacts, release notes, notices, and website
      wording.
- [ ] Owner confirms unsigned status is clearly communicated.
- [ ] Owner commits and reconciles tag `v1.6.2` (currently on `6829f1d`).
- [ ] Owner approves the push, release workflow, and website changes.
- [ ] CI build succeeds from the final tagged commit; tag-version guard passes.
- [ ] Published `SHA256SUMS.txt` matches the uploaded assets exactly.
- [ ] Website no longer describes 1.6.2 as unpublished once the release is
      public.
- [ ] `v1.6.1` remains available until `v1.6.2` is published as latest.

## Code-signing follow-up

This publication does not depend on code signing. No signing workflow is
active, no certificate was purchased, and no SignPath application was
submitted. If signing later becomes available, a subsequent signed release can
replace the unsigned artifacts. See `docs/signing.md`,
`docs/signing-feasibility.md` and `docs/security-audit-1.6.2.md`.

## Not done yet

- No commit, tag move, push, release creation, or website deploy.
- No clean-VM or clean-Windows-profile installer test (isolated directories
  only).
- No real GitHub Actions release run; Python 3.12 was verified by local
  simulation only.
- No signing implementation, certificate purchase or SignPath submission.
- No multi-monitor test (only one display is available); tray icon was not
  visually inspected; Spotify controls were not actuated.
