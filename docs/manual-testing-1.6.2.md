# DeskCompy 1.6.2 — Manual Windows testing checklist

Status: prepared. Some tests were performed with isolated application-data
directories. Others need the owner’s machine or explicit go-ahead.
No destructive operations were run against real user data.

## What was verified here

- Frozen build starts and logs in an isolated temp config folder with offscreen
  Qt. Startup log shows media integration bootstrapping, GSMTC session manager
  acquired, and window shown.
- Full automated test suite passed: **198 tests**, Python 3.10.11 and Python
  3.12.10, offscreen.
- Python 3.12.10 release build steps simulated locally (PyInstaller 6.22.3,
  Inno Setup 6, portable ZIP, SHA-256 file); the built ZIP launched in an
  isolated APPDATA and detected a real Edge GSMTC session. Actual GitHub
  Actions execution is still pending.
- Artifacts rebuilt from the final working tree and cross-checked:
  - `release/DeskCompy-1.6.2-verified-unsigned/DeskCompy-Setup.exe` —
    27,858,802 bytes —
    `F1128B3C26E0FDAAFB856F52D28B0FEA5B21CE542E813C3ED5817598810BDA4E`
  - `release/DeskCompy-1.6.2-verified-unsigned/DeskCompy-Portable.zip` —
    38,000,027 bytes —
    `0A3A793800CF5EAAC79BBD33A02EEFEA95D77012EAC9C84FF55EF5ABD5502C73`
  - Portable ZIP inspected: 222 entries, forward-slash names, top-level
    `DeskCompy.exe`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `SHA256SUMS.txt`
    matches. `DeskCompy.exe` and installer report version `1.6.2`, unsigned.
  - Old `release/DeskCompy-1.6.2-unsigned/` and `rc/` artifacts preserved
    untouched; the old `release/` set is superseded.
- Installer install/uninstall, upgrade from the public 1.6.1 installer and
  portable launch were tested in isolated temporary directories with a
  temporary `APPDATA` and the HKCU uninstall entry snapshotted and restored.
  This is not a clean VM or a clean Windows user profile. The existing local
  install at `%LOCALAPPDATA%\Programs\DeskCompy`, its registry entry and the
  real `%APPDATA%\DeskCompy` data were left unchanged.
- Real-machine checks: Edge GSMTC discovery with play/pause/pause/resume and
  session-end detection (source and packaged builds); Spotify desktop GSMTC
  discovery (paused session, title/artist/album/artwork present, controls
  advertised; controls were not actuated to avoid starting audio); GPU, VRAM
  and GPU temperature readings on the NVIDIA GPU; CPU temperature reported
  `n/a` (no sensor interface); Backup & Restore export/restore/safety-backup
  logic in temporary folders; companion window visibility, drag and saved
  position, and click-through hit-test (`HTTRANSPARENT`). Only one display is
  connected, so multi-monitor behaviour was not tested. The tray icon was not
  visually inspected; its availability was inferred because click-through
  stayed enabled.
- Built-in companion count verified from source: 8 (moth, cat, frog, ghost,
  axolotl, dog, bunny, owl).

## Manual checklist

### 1. Fresh installation
- [ ] Run `DeskCompy-Setup.exe` on a clean Windows user account.
- [ ] Confirm per-user install under `%LOCALAPPDATA%\Programs\DeskCompy`.
- [ ] Confirm no administrator prompt.
- [ ] Confirm Start Menu shortcut and optional desktop shortcut.
- [ ] Launch DeskCompy from the Start Menu.
- [ ] Confirm settings folder created at `%APPDATA%\DeskCompy`.
- Owner action: perform on a test machine or a clean user profile.

### 2. Upgrade from public 1.6.1
- [ ] Install public 1.6.1 first.
- [ ] Use it briefly to create some focus sessions and a custom buddy if desired.
- [ ] Run the 1.6.2 installer over it.
- [ ] Confirm program files are updated.
- [ ] Confirm `%APPDATA%\DeskCompy\settings.json` and `buddies/` are preserved.
- [ ] Confirm the companion, streak and wardrobe are still there.
- Owner action: requires the public 1.6.1 installer and a real 1.6.1 settings
  folder. Do not run on the only copy of important data without a backup.

### 3. Portable ZIP extraction and launch
- [x] Inspect `DeskCompy-Portable.zip`: top-level `DeskCompy.exe`, `LICENSE`,
      and `THIRD_PARTY_NOTICES.md` are present with forward-slash entry names.
- [ ] Extract `DeskCompy-Portable.zip` to a folder and run `DeskCompy.exe`.
- [ ] Confirm it starts and creates `%APPDATA%\DeskCompy` settings.
- [ ] Place an `assets/` folder beside `DeskCompy.exe` and confirm image override
      works, if wanted.
- Owner action: easy to do, but verify on the target Windows version.

### 4. Edge and Spotify music detection
- [ ] Enable Music ▸ Integrations… in the app.
- [ ] Start playback in Microsoft Edge (YouTube or another tab with media).
- [ ] Confirm DeskCompy finds the session and shows track/artist/artwork.
- [ ] Test play/pause, previous, next when the player exposes them.
- [ ] Start playback in Spotify desktop.
- [ ] Confirm session detection and controls when available.
- Owner action: needs Edge and/or Spotify running on the test machine. Some
  browsers only expose media when playing; some controls are greyed out by the
  player, which is expected.

### 5. Floating player
- [ ] Open the floating player from the tray or menu.
- [ ] Confirm it shows current media when Music is active.
- [ ] Move it and confirm it remembers position across restarts.
- [ ] Close it and confirm it can be reopened without losing the main companion.
- Owner action: straightforward on any test machine.

### 6. Backup export and restore using real file dialogs
- [ ] Export a backup through the buddy menu or tray menu.
- [ ] Save the `.deskcompy-backup` file to a chosen folder via the file dialog.
- [ ] Confirm the file is a single UTF-8 JSON file, versioned.
- [ ] Quit DeskCompy.
- [ ] Delete or rename the current settings folder to simulate a fresh start, or
      restore onto a separate data folder.
- [ ] Restore the backup through the menu and file dialog.
- [ ] Confirm the preview appears before restore.
- [ ] Confirm the safety backup of current data is created first.
- [ ] Confirm focus log, streaks, wardrobe, preferences and custom buddies come
      back.
- Owner action: this is the most sensitive test. Use an isolated copy of the
  settings/buddies folders for the restore target, not the only working data.

### 7. Performance dashboard
- [ ] Open Customize… and choose up to two performance indicators.
- [ ] Confirm they appear on the perch plate.
- [ ] Confirm unavailable sensors show `n/a`, not fake values.
- [ ] Confirm selecting none leaves the interface unchanged.
- Owner action: CPU/RAM should work on most PCs; GPU/VRAM/temperature depend on
  the driver and hardware. Verify on the target PC.

### 8. Uninstallation and user-data preservation
- [ ] Uninstall through Settings ▸ Apps, or run the uninstaller from
      `%LOCALAPPDATA%\Programs\DeskCompy`.
- [ ] Confirm program files are removed.
- [ ] Confirm `%APPDATA%\DeskCompy` settings and `buddies/` are kept.
- [ ] Reinstall and confirm the data is still there.
- Owner action: verify on the target machine; the installer is per-user and the
  uninstaller is designed to keep user data, but confirm on the actual Windows
  version and uninstall path used.

## Tests that can be automated safely

- Full unit/integration suite: already automated and passing.
- Frozen build start + log + media bootstrap: can be automated in offscreen mode
  with an isolated temp APPDATA, as done here.
- Backup export/restore logic: already automated with temp folders.
- Settings migration and validation: already automated.
- Custom buddy loading and validation: already automated.
- Installer and portable ZIP packaging: already automated by the build.

## Tests that require owner interaction

- Real upgrade from the public 1.6.1 on the owner’s data or a representative
  copy.
- Real Edge/Spotify media sessions on the owner’s machine.
- Real performance sensor behaviour on the owner’s hardware.
- Real uninstall path and user-data preservation on the owner’s Windows setup.
- UI rendering, tray behaviour, drag/clamp, and visual polish on the owner’s
  display.

## Important rule

Do not mark any manual test as passed unless it was actually performed. Tests
listed above as “owner action” are not counted as passed here.
