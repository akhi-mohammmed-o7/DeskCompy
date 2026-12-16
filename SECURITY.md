# Security notes

DeskCompy is a local desktop toy. It is designed so that nothing it watches,
loads, or draws can turn into a path, a command, or an unexpected network
request. The only network request is the opt-in update check described below.

## What the app touches

- **Input is counts only.** The global hooks record *when* a key or mouse
  button goes down. The character is never stored — held keys are tracked by
  their virtual-key code, not the `pynput` key object — and held-key repeat is
  ignored. Nothing about your typing is written to disk. Half a minute of
  per-second key and click counts is held in memory so the rhythm's steadiness
  can be judged, and cadence is folded into an activity guess a few times a
  second. Those counts die with the process.
- **Media metadata stays local.** The optional Windows media integration uses
  the Windows Global System Media Transport Controls (GSMTC) API to read the
  active session's app identifier, playback state, supported controls, title,
  artist, album, and player-supplied artwork. It does not scan processes or
  windows, read audio, or capture sound. Metadata is held in memory only,
  never written to the log or settings, and never sent over the network.
  Artwork is capped at 4 MB and 1024×1024 before decoding, with a small
  in-memory cache; the panel and floating widget share the same limits. Turn
  the integration off under **Music ▸ Integrations…** to stop all polling.
- **One opt-in network request (update check).** There is no telemetry, no
  automatic update check, no account, and no other network client. Only when
  the user opens **Check for updates** does `update_check.py` make one HTTPS
  GET request to the fixed public endpoint
  `https://api.github.com/repos/akhi-mohammmed-o7/DeskCompy/releases/latest`.
  It sends only the User-Agent `DeskCompy/1.6.2 (Windows; update checker)`.
  It sends no token, cookie, account, machine identifier, settings, logs or
  personal data. As with any HTTPS request, GitHub can see the connection's
  IP address and standard request metadata. The response is size-capped
  (512 KB), parsed as untrusted JSON, and held in memory; only short error
  text may be logged. The check runs off the UI thread with a 15-second
  timeout. On offline, timeout, rate limit or invalid response, the dialog
  shows a clear message and DeskCompy keeps working. Asset links are limited
  to `https://github.com/` and open in the user's browser; the app never
  downloads or installs an update itself. The only file writes
  are `settings.json`, the optional
  user buddy folder, (when you press the button) a template manifest, the
  generated `lumen-chime.wav` / `lumen-cue-*.wav` files next to the settings,
  and `deskcompy.log`. That log records startup versions, paths, and errors so
  a silent `pythonw` failure can be diagnosed; it never contains keystrokes,
  window titles, chat text, or anything typed. Those WAVs are synthesised at
  runtime from fixed tone recipes; no audio is ever recorded or read.
- **One optional registry value.** "Start with Windows" in Customize writes a
  single per-user value under `HKCU\Software\Microsoft\Windows\CurrentVersion\
  Run`. It points at this copy of the app (or at `pythonw` plus `main.py` when
  running from source) and the same switch deletes it. Nothing is installed
  system-wide, and no administrator rights are requested.
- **Chat stays local.** Questions are cleaned and matched against fixed keyword
  rules; answers come from static tables. The open chat panel holds a short
  transcript in memory and clears it when closed. Nothing is logged, saved,
  or sent anywhere. There is no model and no API call.
- **Performance indicators are local.** When the user selects one or two
  metrics, DeskCompy samples only those every 1.5 s (psutil for CPU/RAM;
  NVIDIA's local driver library or Windows PDH performance counters for
  GPU/VRAM/temperature). Readings stay in memory, are never logged or saved,
  and are never transmitted. `n/a` is shown instead of a fabricated value.
  Sampling stops when no metric is selected and on exit.
- **Backups stay local.** Export writes one JSON `.deskcompy-backup` file to a
  location the user chooses; automatic backups go to
  `%APPDATA%\DeskCompy\backups` or a chosen folder. They contain user focus
  data, preferences and custom buddies (manifest and art), never logs,
  caches, generated sounds or credentials. Imported backups are untrusted
  input: bounded size, strict JSON, format/version checks, strict folder and
  file names, no archive extraction, no code execution, no link following,
  a pre-restore safety backup and rollback on failure. Nothing is uploaded.
- **Feedback is opt-in and informed.** The Feedback & Support dialog opens a
  GitHub issue form, GitHub Discussions page, or a configured `mailto:` link
  in the user's own browser/mail app. DeskCompy submits nothing, attaches
  nothing, and never reads files, logs, media metadata or personal paths for
  it. "Copy app info" copies only the app version and Windows version. No API
  keys or tokens are involved.

## Untrusted text

Any text a person can supply — nickname, intention line, buddy manifest,
custom dialogue — goes through `safety.clean_text`:

- control, format, and bidirectional-override characters are removed, so an
  invisible override cannot disguise a short string as something else;
- tabs and newlines become spaces, whitespace collapses, and the result is
  length-capped per surface (16 characters for a nickname, 70 for a tagline,
  80 for an intention, 90 for a dialogue line, 120 for a question).

Rendering never treats that text as markup. The speech bubble and caption paint
plain strings with `QPainter`. Qt renders *tooltips* as rich text, so every
tooltip built from buddy data is passed through `html.escape` first.

## Untrusted files

Custom buddies live in `%APPDATA%\DeskCompy\buddies` (or `assets\custom` beside
the app). Loading them is deliberately narrow:

- the **folder name is the id** and must match `[a-z][a-z0-9_-]{1,23}`;
  symlinks and non-directories are skipped, and an id that collides with a
  built-in is dropped. A manifest can never name a path, so `..`, drive
  letters, and UNC prefixes cannot reach the loader;
- `buddy.json` must be a regular file no larger than 32 KB, parsed with the
  stdlib `json` reader. Nothing is ever evaluated or imported;
- colours must be plain `#rrggbb`; an unknown body shape falls back to the
  drawn moth; dialogue is accepted only for known situations, with per-line
  and per-situation caps;
- images are rejected before decoding when they exceed 4 MB, are symlinks, or
  report a size over 1024×1024. Qt identifies the real format and only
  `png`, `jpeg`, and `webp` are accepted, so a renamed SVG/GIF is not passed
  to another image plugin. A numbered sequence stops at 24 frames or a
  24-megapixel budget. This blocks decompression bombs.

A broken or hostile manifest is skipped and logged; it can never stop the app
from starting or take over an existing buddy. The loader stops after 256
folder entries and 64 valid buddies, so a huge or malicious directory cannot
stall startup.

`settings.json` is treated as untrusted too: reads are capped at 128 KB,
non-finite numbers and deeply nested JSON are rejected, coordinates and
counters are bounded, and saves go through a unique temporary file rather than
a predictable one. A corrupted settings file falls back to defaults instead of
crashing the app.

## Supply chain and distribution

The Windows build is **not code-signed** (no certificate exists yet; the
SignPath Foundation and paid options were investigated in
[docs/signing.md](docs/signing.md)), so SmartScreen may warn on first launch.
Signing would establish a publisher identity, but SmartScreen reputation can
take time to build and Smart App Control is a separate mechanism; never
instruct users to disable Windows security. The release publishes a SHA-256
checksum file next to the installer; verify it if you downloaded from anywhere
other than this repository's Releases page. The app never downloads or
installs an update itself: **Check for updates** fetches release metadata at
the user's request and opens the release/download links in the browser, so a
new build is always a deliberate download.

The media bridge uses the optional PyWinRT 3.2.1 wheels (`winrt-Windows.*`),
installed from PyPI like PyQt6. They are ordinary Python extension modules,
not downloaded at runtime; the app never fetches an integration, plugin, or
profile. Builds run on GitHub Actions from the tagged commit. The workflow has
read-only checkout credentials, uses the repository token only to attach the
release assets, and Dependabot watches the Python and Actions dependencies.
Treat a custom buddy pack like any other downloaded file: art is decoded by Qt
and should come from someone you trust.

## Local privilege

The app runs with the same rights as the user and installs nothing. It adds no
startup entry unless you turn one on in Customize; that entry is per-user and
removable from the same dialog. Ghost perch (click-through) is refused when no tray icon
exists, because that would otherwise be a way to lock the window away with no
way back.
