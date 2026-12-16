# App Environments & Integrations

DeskCompy has one implemented environment today: **Music**, backed by the
Windows Global System Media Transport Controls (GSMTC) API. The other four
environment categories are defined in code so their settings and future
integrations have a stable home, but they are **planned and unavailable**.
They are never activated, shown as connected, or given working controls.

Everything here is local. There is no account, OAuth, API key, plugin
download, audio capture, process scanner, or network request.

## Status

| Environment | State | What it does |
| --- | --- | --- |
| Music | Implemented | Reads Windows media sessions; shows track, artwork, state; offers supported controls; drives a dancing buddy. |
| Study | Planned | No study detection. |
| Gaming | Planned | No game detection. |
| Development / Work | Planned | No editor or build detection. |
| Entertainment | Planned | No video or streaming detection. |

### Supported applications

The generic baseline is **any application that publishes a Windows media
session**. Windows decides which apps appear and which controls they expose.
This is deliberately not a claim that every player is fully controllable.

On the development machine, the generic path was verified in source against
a **Brave** session (session discovery, title/artist/artwork reads, playback
state, and the play/pause capability; next/previous were reported unavailable
by that session and stayed disabled, as intended). In the **packaged 1.6.2
candidate build**, verification logs (no metadata, only presence flags) show:

- **Microsoft Edge (YouTube in browser)**: session `MSEdge`, status playing,
title/artist/artwork present, shown as playing.
- **Spotify desktop**: session
`SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify`, status playing,
title/artist/album/artwork present, shown as `Playing · Spotify`.

Other players were not available for packaged testing.

**Dedicated application profiles shipped: none.** A profile is a verified
session identifier plus a friendly label. The infrastructure exists
(`AppProfile` and `PROFILES` in `integrations/music.py`), but no music-player
identifier could be verified in this environment, so none was invented.
Unprofiled sessions still work generically and display a short label derived
from the identifier Windows reports. Add a profile only after confirming the
real identifier on a Windows machine:

```python
AppProfile(
    session_id="Exact.Id!ReportedByWindows",  # observed, never guessed
    name="Friendly name",
    notes="What was tested and which controls worked.",
)
```

Do not add a profile from a vendor name, a guessed package family, or another
platform's identifier.

## Connecting

### Automatic detection

With **Detect the active media session automatically** on, DeskCompy asks
Windows for sessions and follows the system's current session. If there is no
current session, it prefers a playing session, then a paused one. When several
are playing, the application priority list decides; otherwise the current
session wins, then the first playing/paused session.

Automatic polling runs only while it is useful: when auto-detection, a manual
session, Music mode, or a music surface (Now playing panel, floating player,
or Integration Manager) needs it. Closing those surfaces lets an otherwise
idle backend stop.

### Manual connection

Pick a running player from **Music ▸ Integrations…**. That choice is a
promise: if the player is not running, DeskCompy waits for it instead of
silently switching to another player. **Automatic (system choice)** clears
the manual choice. Manual selection works even when automatic detection is
off.

The session list refreshes as Windows reports changes. A saved choice that is
not running stays in the list as *Selected player (not running)*.

### Controls

Play/pause, previous, and next come from the player's current playback
capabilities. A control the player does not advertise is disabled in the menu,
panel, and widget, with a tooltip explaining why. There is no seek, volume, or
playlist control in this version.

## The Music environment

Music becomes the primary environment when it is enabled and the connected
session is **playing or paused**, with either auto-detection or a manual
session selected. Pausing keeps the environment and the panel available;
automatic dancing stops.

- The body settles into the calm rhythm. A looping **groove** gesture adds a
  two-beat sway and soft notes.
- Dancing follows **Automatic** (playing only), **Always sway while Music is
  active** (playing or paused), or **Never dance**.
- **Pause all environment reactions temporarily** hides environment-driven
  animation without disabling controls or closing the player.
- **Focus always wins.** During a focus session the focus pose stays, and
  groove/tricks are suppressed. When focus ends, the music environment
  resumes if it is still active.
- Activity inference, glimmer earning, streaks, and chatter are unchanged.
  The environment layer does not rewrite `activity` or the Activity Pin.

### Opening it

- Right-click the buddy or the tray icon, then **Music**.
- **Music mode** keeps Music primary until turned off.
- **Now playing…** opens the non-modal panel.
- **Floating player** opens a small independent widget. It is remembered
  across restarts (position included), can be dragged, and closes without
  quitting DeskCompy. It never captures input intended for the buddy.
- **Integrations…** opens the manager.

## Priorities and override

- A **manual environment** overrides automatic selection, but only for an
  implemented environment that is enabled and available.
- Otherwise the highest-priority **active** environment wins. Today only Music
  can be active, so the environment list shows Music plus a note that the
  others are planned.
- **Application priority** is an ordered list of session identifiers used when
  several sessions are playing. Manual session choice outranks it.

## Settings and migration

`settings.json` is now schema version 4. The music and environment fields
below arrived in schema version 3, and schema version 4 added performance and
backup fields. Older files are read normally and receive the new defaults;
unknown or malformed values are dropped, not trusted.

New fields:

| Field | Default | Meaning |
| --- | --- | --- |
| `music_enabled` | `true` | Master switch for the media integration. |
| `music_auto_detect` | `true` | Follow Windows' current session. |
| `music_dance` | `"auto"` | `"auto"`, `"on"`, or `"off"`. |
| `music_manual_session` | `""` | Exact saved session identifier, if pinned. |
| `music_widget_open` | `false` | Restore the floating player at launch. |
| `music_widget_x`, `music_widget_y` | `null` | Last widget position, clamped on screen. |
| `environment_manual` | `""` | Manual environment key; only implemented keys persist. |
| `environment_reactions` | `true` | Environment-driven animation on/off. |
| `environment_priority` | Music, Study, Gaming, Development, Entertainment | Ordered list; normalised to every known key. |
| `app_priority` | `[]` | Up to 32 exact session identifiers. |

Settings saves use the same bounded, atomic path as the rest of DeskCompy.
Track metadata is **not** saved.

## Dependencies and compatibility

`requirements.txt` pins the media bridge to PyWinRT **3.2.1**:

- `winrt-Windows.Media.Control`
- `winrt-Windows.Storage.Streams`
- `winrt-Windows.Foundation`
- `winrt-Windows.Foundation.Collections`

Version 3.2.1 supports Python 3.10 and was verified on Python 3.10 and 3.13
in this repository; newer Windows-SDK-aligned PyWinRT releases require
Python 3.11 or newer. The rest of DeskCompy remains
compatible with Python 3.10 even if the optional packages cannot be
installed. On non-Windows systems, or when the packages are absent, the
Integration Manager says the integration is unavailable and everything else
keeps working. The deprecated `winsdk` package is not used.

## Privacy and performance

- One worker thread polls at most once per second, only while needed.
- Session lists and track changes are deduplicated; a steady track does not
  emit repeated snapshots.
- Artwork is bounded to 4 MB and 1024×1024 before decoding, cached in a small
  in-memory LRU, and never written to disk.
- The backend never logs track titles, artists, or artwork. Errors are short,
  metadata-free messages.
- WinRT errors are contained in the backend thread and surface as an
  integration state; they cannot crash the Qt event loop.
- Stop signs are checked between calls, timeouts wrap every WinRT await, and
  the worker is a daemon thread joined on shutdown. Late callbacks after a
  stop are ignored.
- Enable/disable and start/stop operations are idempotent.

## Extending it

1. Add an `EnvironmentSpec` with `implemented=True` only when it works.
2. Add an integration module with a descriptor, lifecycle, and callbacks.
3. Register it in the manager's arbitration map and expose it in the
   Integration Manager.
4. Keep the generic backend protocol in `integrations/base.py`; do not let a
   third-party plugin load arbitrary code.
5. The `AudioAnalysisProvider` protocol is a reserved seam only. Beat
   detection, humming, and copyrighted-song extraction are **not**
   implemented and must not be presented as available.

## Manual Windows checks

These still need a human on a machine with real players:

- Play/pause, previous, and next against Spotify, Apple Music, VLC, Windows
  Media Player, and a browser session.
- Pausing, closing the player, and switching the system current session while
  Music is primary.
- Focus starting and ending while music plays.
- Floating-widget positioning, click-through, and multi-monitor coordinates.
- Capturing real AUMIDs for dedicated profiles. The packaged Spotify log
  recorded `SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify`; a profile can be
  added only deliberately after deciding the friendly label is useful (the
  generic label already reads `Spotify`). Other profiles remain empty on
  purpose.
- Music behaviour while the new optional performance indicators are active
  (both are local timers on the Qt thread; no interaction is expected, but it
  was not measured on real players).
