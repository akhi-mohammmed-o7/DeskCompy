# DeskCompy

**A small companion that lives on your desk, notices your rhythm — never your words — and keeps you company while you work, study, or play.**

[![CI](https://github.com/akhi-mohammmed-o7/DeskCompy/actions/workflows/ci.yml/badge.svg)](https://github.com/akhi-mohammmed-o7/DeskCompy/actions/workflows/ci.yml)
[![Website](https://img.shields.io/badge/website-DeskCompy-f2b56b.svg)](https://akhi-mohammmed-o7.github.io/DeskCompy/)
[![License: MIT](https://img.shields.io/badge/license-MIT-f2b56b.svg)](LICENSE)
![Platform: Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-5b7cfa.svg)
![Python: 3.10+](https://img.shields.io/badge/python-3.10%2B-3d8f6d.svg)

**[Download DeskCompy for Windows 10/11 →](https://github.com/akhi-mohammmed-o7/DeskCompy/releases/latest/download/DeskCompy-Setup.exe)**

![The eight DeskCompy buddies](docs/screenshots/buddies.png)

Eight hand-drawn buddies — **Lumen** the lantern moth, **Mochi** the loaf cat,
**Pip** the pocket frog, **Wisp** the desk ghost, **Nori** the axolotl,
**Rex** the dog, **Pipkin** the bunny, and **Hoot** the owl. They breathe,
blink, groom, splash, and occasionally show off, all in a frameless little
window that sits above your desktop.

DeskCompy is local-only by design: no account, no telemetry, and no reading
of what you type. The only network request is the opt-in update check you
open yourself (see Privacy and safety). The optional Windows media integration
reads the track details Windows already exposes — only while it is enabled.

## Features

**A companion that reacts**
- Activity is inferred from input *cadence* only — fast typing reads as work,
  steady typing as study, ordinary clicking as work, rapid clicking as gaming,
  and quiet as hanging out. No keys, titles, or screens are read.
- Expressions, captions, glimmer bars, and idle motion follow the rhythm, with
  hysteresis so it does not flicker between moods.
- Each buddy has its own trick idiom: the moth and owl flap, the cat and dog
  groom and wash a paw, the axolotl sits in rippling water, the frog croaks,
  the ghost flickers, the bunny binkies. Tricks run every 30–75 seconds, with
  signature gestures weighted; the smaller motions loop continuously.
- Pin an activity when the guess is wrong; auto-detection resumes when asked.

**Focus that leaves a trace**
- A 5–60 minute focus timer (quick lengths or custom) with a serious pose, an
  intensity ring, and a sweeping pocket watch. Optional desk dimming follows
  the timer, plus "Go again" to repeat.
- Finished sessions build **daily streaks** (consecutive days with at least one
  session; yesterday still counts until today ends) and unlock wardrobe pieces.
- **Exclusive streak set:** Ember circlet at 3 days, Streak medal at 7,
  Constellation cape at 14.
- **Session log** (Focus ▸ Session log…) shows the last seven days with each
  session's time and length, the week's totals, and current/best streak.
- A wardrobe of hats, glasses, neckwear, and capes — most earned through
  minutes or sessions, with requirements shown on each locked row.

**Music, with your buddy**
- Connect to the media player Windows is already running through **GSMTC**
  (Global System Media Transport Controls). No account, API key, or audio
  capture is involved.
- The buddy can enter a **Music environment**, show what is playing, and sway
  to a looping groove (automatic, always-on, or off). Focus still wins:
  dancing and music-only visuals pause during a focus session.
- Open **Now playing…** from the right-click or tray menu, or keep the
  optional **floating player** on screen. Play/pause, previous, and next are
  enabled only when the player says it supports them.
- Choose automatic detection or pin a specific running player under
  **Music ▸ Integrations…**. Application and environment priorities decide
  which session wins when more than one is active.
- Study, Gaming, Development/Work, and Entertainment are reserved and shown
  as **planned**, never as working controls.

**Make it yours**
- Eight coat tints plus natural, and eight glass palettes (amber, tide, ink,
  moss, rose, dusk, frost, ember), switchable from the menu or Customize.
- Nickname, a one-line intention, water reminders, ambient chatter (off by
  default), start-with-Windows, ghost perch (click-through), and mute.
- **Check for updates** asks GitHub's public Releases API for the latest
  published release, compares it with this build, and shows the version,
  release date, notes and a download link. Links open in your browser;
  nothing is downloaded or installed automatically. If you are offline or
  GitHub is unavailable, it shows a clear message and the app keeps working.
- Drop in your own art or your own buddy: see
  [`assets/PLACE_IMAGES_HERE.txt`](assets/PLACE_IMAGES_HERE.txt).
- Soft synthesised cues (focus tick, wings, grooming, water, croak, flicker,
  binky) generated locally — no audio files to download.

**Your data, your call**
- **Backup & Restore** in the buddy menu exports one portable
  `.deskcompy-backup` file with your focus log, streaks, wardrobe progress,
  preferences and custom buddies (with art). Restore shows a preview, saves a
  safety backup first, and rolls back on failure. Optional automatic backup
  once a day keeps the newest 5 copies locally. See
  [docs/backup-and-restore.md](docs/backup-and-restore.md).
- **Feedback & Support** in the menu: public GitHub issue forms for bugs,
  features and general feedback, plus private feedback when the owner
  configures a verified contact address. Nothing is attached automatically.
  See [docs/feedback.md](docs/feedback.md).
- Optional **performance indicators** on the plate: pick up to two of CPU,
  GPU, RAM, VRAM, CPU temp or GPU temp under **Customize…**. Readings stay on
  this computer, unavailable sensors show `n/a`, and selecting none leaves the
  interface unchanged. See [docs/performance-indicators.md](docs/performance-indicators.md).

| Focus | Palettes |
| --- | --- |
| ![Focus timer](docs/screenshots/focus.png) | ![Four glass palettes](docs/screenshots/palettes.png) |

## Download and install (Windows 10/11)

**[Download DeskCompy-Setup.exe →](https://github.com/akhi-mohammmed-o7/DeskCompy/releases/latest/download/DeskCompy-Setup.exe)**

One file, about 24 MB. No Python, no repository, no build tools.

1. Run the downloaded installer. It installs for your user only — no
   administrator prompt.
2. Launch **DeskCompy** from the Start Menu (or the desktop shortcut, if you
   chose one).

Settings live in `%APPDATA%\DeskCompy`; the uninstaller leaves them alone, so
reinstalling keeps your buddy, streak and wardrobe.

Prefer no installer? Download
[`DeskCompy-Portable.zip`](https://github.com/akhi-mohammmed-o7/DeskCompy/releases/latest/download/DeskCompy-Portable.zip),
unzip it anywhere, and run `DeskCompy.exe`.

> **Windows may show “Windows protected your PC” on first run.** DeskCompy is
> **not code-signed yet** (signing is being investigated; see
> [docs/signing.md](docs/signing.md)). Choose **More info → Run anyway** only
> if you downloaded from the official Releases page. The app is open source,
> works offline, and its only network request is the update check you start
> yourself; the source is right here. Signing establishes a
> publisher identity, but SmartScreen reputation can take time to build, and
> Windows Smart App Control can treat signed and unsigned apps differently.
> Never disable SmartScreen, Smart App Control or Defender to run an app.
>
> **Verify the download (optional):** the release also publishes
> `SHA256SUMS.txt`. In PowerShell, run
> `Get-FileHash .\DeskCompy-Setup.exe -Algorithm SHA256` and compare the result
> with the matching line in that file. Once a signed build is published,
> `Get-AuthenticodeSignature .\DeskCompy-Setup.exe` shows its publisher.

## Run from source (developers)

Requires **Python 3.10+**.

```bash
git clone https://github.com/akhi-mohammmed-o7/DeskCompy.git
cd DeskCompy
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Prefer no console window: double-click **`launch.bat`** (it uses `pythonw`
when available).

## Build a release yourself

```bash
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm deskcompy.spec
```

That creates `dist/DeskCompy/`. To wrap it in the installer, install
[Inno Setup](https://jrsoftware.org/inno-setup/) (free) and run:

```bat
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" /DAppVersion=1.6.2 installer\DeskCompy.iss
```

If Inno Setup was installed for your user only, use
`%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe` instead. The result is
`dist\DeskCompy-Setup.exe`.

The tag workflow does both automatically: pushing a `v*` tag builds the
installer, the portable zip and SHA-256 checksums, then attaches them to the
GitHub Release. An `assets` folder placed next to `DeskCompy.exe` overrides
bundled images, so art can be swapped without a rebuild.

## Using DeskCompy

- **Move it:** left-drag anywhere; it clamps to the screen and snaps to a
  corner when released nearby.
- **Menu:** right-click the buddy (or the tray icon). Activity, buddies,
  Focus, Music, Glass, Customize, Wardrobe, mute, ghost perch, updates, and
  quit live there.
- **Talk:** the chat panel understands ordinary phrasing (greetings, "what are
  you doing", "what's up", time/date, jokes, study, feelings) using local
  phrase matching and scripted replies. It clears when closed; nothing is
  stored or sent.
- **Music:** right-click the buddy or tray icon, open **Music**, then
  **Integrations…** to enable Windows media sessions. **Music mode** keeps the
  environment primary; **Floating player** shows a small independent widget.
  The widget remembers its position and can be closed without affecting the
  buddy. See [docs/integrations.md](docs/integrations.md) for details.
- **Tray:** closing the companion keeps the tray icon available; choose
  "Close Companion" to exit fully.
- **Backup & Restore:** right-click the buddy or tray icon, choose
  **Backup & Restore…**, then **Export Backup…** or **Restore Backup…**. The
  dialog does not need a wizard; it shows what is included and excluded.
- **Feedback & Support:** the same menu has **Feedback & Support…** for public
  GitHub forms and private feedback when configured.
- **Performance indicators:** open **Customize…** and choose up to two under
  **Performance indicators**. They appear as one small line on the plate.
- **Settings** are saved to `%APPDATA%\DeskCompy\settings.json`; delete the
  file to start fresh. Custom buddies live in the same folder under `buddies`.
  Automatic backups (if enabled) go to `%APPDATA%\DeskCompy\backups`.

## Privacy and safety

- Input hooks record only **that** a key or click happened — never which key.
  Per-second counts stay in memory and die with the process.
- When the Windows media integration is enabled, track details and
  player-supplied artwork come from Windows GSMTC and stay in memory. They
  are never logged, stored, or sent; turn the integration off under
  **Music ▸ Integrations…**.
- **Update check is opt-in.** No automatic checks and no telemetry. Only when
  you open **Check for updates** does DeskCompy make one HTTPS request to
  `https://api.github.com/repos/akhi-mohammmed-o7/DeskCompy/releases/latest`
  with a plain User-Agent (`DeskCompy/1.6.2 (Windows; update checker)`). It
  sends no account, token, cookie, machine ID or personal data; GitHub sees
  your IP address as with any web request. The response (version, notes,
  date, links) stays in memory. Download and release links open in your
  browser, so nothing is downloaded or installed by the app. A timeout,
  rate limit or offline state shows a message; DeskCompy stays usable
  without the internet except for this check and links you open yourself.
- Chat replies are static local strings; transcripts are never written.
- **Feedback** opens GitHub or your email app only when you click; DeskCompy
  sends nothing and attaches nothing. "Copy app info" copies only the app and
  Windows version.
- **Performance indicators** are read locally (psutil for CPU/RAM, NVIDIA
  driver or Windows performance counters for GPU/VRAM/temperature), kept in
  memory, never logged or transmitted. Unavailable sensors show `n/a`.
- **Backups** are local files you choose (or `%APPDATA%\DeskCompy\backups`
  for automatic ones). They contain your focus data, preferences and custom
  buddies, never logs, caches or credentials. Imported backups are validated
  as untrusted input and restored atomically with rollback.
- Custom buddy files are treated as untrusted: manifests are size-capped,
  paths are constrained to the buddy folder, images are decoded with limits,
  and nothing is executed.
- The optional startup entry is a single per-user `HKCU` value, removable from
  the same dialog.

See [SECURITY.md](SECURITY.md) for the full threat model.
See [docs/PRIVACY.md](docs/PRIVACY.md) and
[docs/CODE_SIGNING_POLICY.md](docs/CODE_SIGNING_POLICY.md).

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Nothing appears | Check the tray icon; the window may be hidden behind another app. Use the tray menu to show it. |
| `launch.bat` flashes and closes with no buddy | Run `launch.bat` from a terminal to see the message, and read `%APPDATA%\DeskCompy\deskcompy.log`. Most often no Python with PyQt6 is on PATH; `launch.bat` now says which interpreter it tried. |
| Not starting with Windows | Turn "Start with Windows" in Customize off and on again; the app also repairs a lost or Task Manager-disabled startup entry the next time it runs. |
| Activity never changes | Global input hooks are Windows-focused. Some security tools block them; add an exception or pin an activity manually. |
| No sounds | "Mute alerts and sounds" may be on. Cues are intentionally quiet; check the system mixer. |
| Music says unavailable | The optional Windows packages are missing or the app is not on Windows. Install `requirements.txt` (PyWinRT 3.2.1 supports Python 3.10+; verified on 3.10 and 3.13), then reopen **Music ▸ Integrations…**. |
| Music finds no session | Start playback in an app that publishes a Windows media session, then press **Refresh** in **Integrations…**. Some apps expose only when playing. |
| Music controls are greyed out | Windows reports that the player does not allow that control. This is normal for many browser sessions. |
| Custom buddy not listed | Check the slug (`[a-z][a-z0-9_-]{1,23}`), the 32 KB manifest cap, and the `buddy.json` syntax; custom buddies load at startup, so restart after adding one. Logs name the reason. |
| Performance indicator shows `n/a` | That sensor is not available on this PC or driver. CPU/GPU temperature often needs a sensor provider Windows does not expose; nothing is faked. Choose another metric or none. |
| Backup restore says the file is invalid | Select a `.deskcompy-backup` file exported by DeskCompy 1.6.2. Backups from a newer format version are rejected until you update DeskCompy. |
| Automatic backup did not run | Check that the chosen folder exists and is writable. DeskCompy logs a short warning and retries after an hour; it never blocks startup. |
| Private feedback is disabled | The project owner has not configured a verified private contact address yet. Use the public GitHub forms in the meantime. |

## Project layout

| Path | Purpose |
| --- | --- |
| `main.py` | Qt application entry point. |
| `ui_engine.py` | Window, menu, dialogs (customize, wardrobe, focus log), focus flow. |
| `painter.py` | All vector art: bodies, faces, props, accessories, effects. |
| `characters.py` | The eight built-in buddies and custom-buddy installation. |
| `activity.py`, `tracker.py` | Cadence tracking and activity inference. |
| `rituals.py`, `focus_history.py` | Focus timer, session log, streaks. |
| `rewards.py`, `theme.py` | Accessory catalogue/unlock rules, coats and palettes. |
| `chatter.py`, `converse.py` | Local dialogue; phrase-matched replies, time/date, small talk. |
| `sounds.py`, `chime.py` | Synthesised cues; no audio assets. |
| `integrations/` | Windows media sessions, environment arbitration, music UI, Integration Manager. |
| `settings_store.py`, `paths.py` | Validated persistence (schema 4) and app locations. |
| `backup.py` | Versioned backup export/restore, safety checks, automatic backups. |
| `feedback.py`, `sysmon.py` | Feedback destinations/privacy text; local performance sampling. |
| `custom.py`, `safety.py` | Untrusted custom-buddy loading and text sanitising. |
| `docs/` | Website, integration notes, backup, performance, feedback, signing and audit docs. |
| `installer/` | Inno Setup script for the Windows installer. |
| `tests/` | 198 unit tests, no display or audio required. |

## Development

```bash
python -m unittest discover -s tests
```

Tests run offscreen with `QT_QPA_PLATFORM=offscreen`. CI covers Python 3.10
and 3.13 on Windows. Contributions are welcome — read
[CONTRIBUTING.md](CONTRIBUTING.md) first.

## License

[MIT](LICENSE). The buddy art is original vector code, so you can fork it,
recolour it, and make it your own.

Third-party licence texts are in [LICENSES/](LICENSES/) and
[docs/THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md).
