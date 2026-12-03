# Security notes

DeskCompy is a local desktop toy. It is designed so that nothing it watches,
loads, or draws can turn into a path, a command, or a network request.

## What the app touches

- **Input is counts only.** The global hooks record *when* a key or mouse
  button goes down. The character is never stored — held keys are tracked by
  their virtual-key code, not the `pynput` key object — and held-key repeat is
  ignored. Nothing about your typing is written to disk. Half a minute of
  per-second key and click counts is held in memory so the rhythm's steadiness
  can be judged, and cadence is folded into an activity guess a few times a
  second. Those counts die with the process.
- **No network.** There are no HTTP clients, sockets, telemetry, or automatic
  update checks in the code. The **Check for updates** menu item passes the
  fixed GitHub release URL to your default browser through the operating
  system; it sends no data and makes no request itself. The only file writes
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

The Windows build is **not code-signed** (certificates cost money), so
SmartScreen may warn on first launch. The release publishes a SHA-256 checksum
file next to the installer; verify it if you downloaded from anywhere other
than this repository's Releases page. The app never downloads or installs an
update itself: **Check for updates** only opens the fixed GitHub release page
in your browser, so a new build is always a deliberate download.

Builds run on GitHub Actions from the tagged commit. The workflow has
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
