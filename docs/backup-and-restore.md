# Backup & Restore (DeskCompy 1.6.2)

DeskCompy keeps your data on your own computer. **Backup & Restore** is in the
buddy menu (right-click the buddy or the tray icon) so you can move that data
to a new computer, keep a personal copy, or recover from accidental loss.
Nothing is uploaded or sent over the network.

## What DeskCompy actually saves

DeskCompy 1.6.2 has no separate database. All user-created data lives in two
places under `%APPDATA%\DeskCompy`:

| Where | What it holds |
| --- | --- |
| `settings.json` | Focus session log, streaks, session counts and minutes, unlocked **Wardrobe** pieces and the equipped accessory, glimmer history, and preferences (buddy, nickname, intention, palette, coat, activity pin, music and environment settings, performance indicators, automatic-backup preference). |
| `buddies\` | Custom buddies you authored: each folder's `buddy.json` manifest and its PNG/JPEG/WebP art. |

**The Wardrobe is part of your saved data.** The accessories in the Wardrobe
are unlocked from your saved focus sessions, minutes and streaks, so backing
up settings preserves your wardrobe progress and the accessory you are wearing.
There are no other user-created collections or item lists in this version, and
this backup does not claim to cover any.

## What is included

- Focus log, streaks, total sessions, total focus minutes.
- Wardrobe progress and the equipped accessory (an unearned accessory is
  dropped on restore, never restored by cheating).
- Glimmer today/week history.
- Preferences: buddy, nickname, intention, palette, coat, chatter, activity
  pin, focus timer settings, music/environment settings, performance
  indicators, automatic-backup preference and copy limit.
- Custom buddies: manifest and supported art files.

## What is excluded

- Window and floating-player positions (`x`, `y`, `music_widget_x`,
  `music_widget_y`).
- The start-with-Windows switch (the registry entry is the truth on each PC).
- The water reminder timestamp.
- The local backup folder path and last-backup time.
- Logs (`deskcompy.log`), generated sound files (`lumen-*.wav`), caches,
  and any credentials, tokens or API keys.

The Backup & Restore dialog shows this same list in short form before you
export.

## Export Backup

1. Right-click the buddy or the tray icon, then **Backup & Restore…**.
2. Choose **Export Backup…** and pick a file name.
3. DeskCompy writes **one UTF-8 JSON file** with the suffix
   `.deskcompy-backup`. It never overwrites an existing file without asking.

## Restore Backup

1. Choose **Restore Backup…** and pick a `.deskcompy-backup` file.
2. DeskCompy validates the file and shows a summary: the backup's DeskCompy
   version and date, focus sessions and minutes, streaks, wardrobe count and
   equipped accessory, and custom buddies with art file count.
3. Confirm the restore. DeskCompy first saves a **safety backup** of your
   current data in a `backups` folder next to your settings file.
4. Restore runs. The summary and result are shown; errors are explained in
   plain words.

### Restore behaviour

- **Settings and progress are replaced** by the backup's user data. Window
  positions, the startup switch, the backup folder and the last-backup time
  keep their current local values.
- **Custom buddies are merged by folder name.** A buddy with the same folder
  name as one in the backup is replaced; other custom buddies you already have
  are kept. There is no duplicate-name conflict because the folder name is the
  buddy's identity.
- If anything fails during the write or the verification step, DeskCompy puts
  the previous settings and custom buddy files back and tells you your
  previous data was kept.
- Restart DeskCompy to load restored custom buddy art; restored focus data,
  wardrobe progress and preferences appear immediately.

## Format and compatibility

- Format marker: `"format": "deskcompy-backup"`.
- Format version: `"format_version": 1` for 1.6.2.
- Also records `app_version` and a UTC `created` timestamp.
- A backup from a newer, unsupported format version is rejected with a clear
  message instead of being half-applied.
- Backups are portable across Windows user accounts and computers because
  they contain no machine paths. Restoring onto a separate data folder was
  tested on the development machine; a second physical PC was not available
  for testing, so cross-device restore is expected to work but is not claimed
  as hardware-tested.

## Automatic backups

In the same dialog:

- **Back up automatically once a day**: off by default.
- **Backup folder**: defaults to `%APPDATA%\DeskCompy\backups`; you can choose
  another folder, or return to the default.
- **Automatic copies to keep**: default 5 (allowed range 1–50). Older
  `deskcompy-auto-*.deskcompy-backup` files beyond this count are removed;
  other files in the folder are never touched.
- The last automatic backup time is shown in the dialog.

DeskCompy checks shortly after startup and then every 30 minutes whether a day
has passed since the last automatic backup. A failed backup (missing drive,
read-only folder) is logged without names or paths beyond a short error, is
not marked as done, and is retried after an hour. Automatic backups are local
files only and are never uploaded.

## Safety and security

Imported backups are treated as untrusted input:

- Maximum backup file size 8 MB; bounded, strict JSON parsing (NaN/Infinity
  rejected).
- Format marker and format version checked; unknown newer versions rejected.
- Settings are validated by the same scheme as `settings.json`: unknown keys
  are ignored, numbers are bounded, strings are cleaned and capped.
- Custom buddy folder names must match the strict slug pattern; built-in
  buddy names and path separators are rejected.
- Art file names must match a strict `name.ext` pattern with only `.png`,
  `.jpg`, `.jpeg` or `.webp`; sizes are capped (4 MB each, 16 MB total,
  24 files per buddy, 32 buddies).
- Nothing in a backup is executed, imported as code, or extracted as an
  archive: the backup format is plain JSON, so there is no zip extraction and
  no archive path traversal.
- Symlinks and Windows junctions are never followed while writing.
- Writes use unique temporary files in the target folder and atomic replace.
- Manual export refuses to overwrite silently; restore always makes a safety
  backup first and rolls back on failure.
- Automatic backups never leave the machine.

## Known limitations

- A pre-restore safety backup keeps only the latest one per restore; automatic
  cleanup prunes only `deskcompy-auto-*` files.
- The backup stores custom buddy manifests as text and re-validates them on
  load, as always; art is stored byte-for-byte.
- There is no cloud sync and no automatic restore.
