"""Portable Backup & Restore for DeskCompy's saved user data.

DeskCompy 1.6.2 keeps its user-created data in two places:

* ``settings.json``: the focus session log, streaks, session counts, unlocked
  wardrobe pieces and the equipped accessory, glimmer history, and all user
  preferences.  The Wardrobe is derived from this focus data, so backing up
  settings preserves wardrobe progress and the chosen accessory.
* ``%APPDATA%\\DeskCompy\\buddies``: user-authored custom buddies (manifest and
  supported PNG/JPEG/WebP art).

There are no other user-created collections in this version.  The backup file
is a single UTF-8 JSON document with the suffix ``.deskcompy-backup`` (no zip
archive, so there is no extraction step and no archive path traversal).  It is
versioned with ``format`` and ``format_version``.

Imported files are treated as untrusted input: size caps, strict JSON parsing,
format and version checks, slug and file-name validation, bounded base64
decoding, no symlink following, no overwriting without confirmation, a safety
backup before restoring, and rollback if anything fails.  Nothing is uploaded
or sent over the network.
"""

from __future__ import annotations

import base64
import binascii
import json
import logging
import math
import os
import re
import tempfile
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import focus_history
import rewards
import settings_store
import paths
from characters import BUILTIN_KEYS
from custom import _is_link
from paths import VERSION
from safety import clean_slug, clean_text

log = logging.getLogger("lumen.backup")

BACKUP_FORMAT = "deskcompy-backup"
BACKUP_FORMAT_VERSION = 1
BACKUP_SUFFIX = ".deskcompy-backup"
MAX_BACKUP_BYTES = 8 * 1024 * 1024
MAX_BUDDY_MANIFEST_BYTES = 32 * 1024
MAX_CUSTOM_BUDDIES = 32
MAX_BUDDY_FILES = 24
MAX_BUDDY_FILE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_BUDDY_BYTES = 16 * 1024 * 1024
AUTO_BACKUP_INTERVAL_SECONDS = 24 * 60 * 60
DEFAULT_KEEP = 5
MAX_KEEP = 50

_ART_NAME = re.compile(r"[a-z0-9_-]{1,40}\.(?:png|jpe?g|webp)\Z")

# Machine-local or transient settings that a backup never carries to another
# computer.  They keep their current value on restore.
EXCLUDED_SETTINGS = frozenset(
    {
        "x",
        "y",
        "music_widget_x",
        "music_widget_y",
        "launch_at_start",
        "next_water_epoch",
        "backup_dir",
        "last_backup",
    }
)

SETTINGS_DESCRIPTION = (
    "Focus session log, streaks, session counts, wardrobe unlocks and the "
    "equipped accessory, glimmer history, and preferences (buddy, nickname, "
    "intention, palette, coat, activity pin, music and environment settings, "
    "performance indicators, automatic-backup preference)."
)
EXCLUDED_DESCRIPTION = (
    "Window and player positions, the start-with-Windows switch, the water "
    "reminder time, the local backup folder and last-backup time. Logs, "
    "caches, generated sound files and credentials are never included."
)


class BackupError(Exception):
    """A user-facing backup or restore problem."""


# ---------------------------------------------------------------------------
# Collecting data
# ---------------------------------------------------------------------------


def collect_custom_buddies(folders: list[Path] | None = None) -> dict[str, dict]:
    """Validated custom buddy folders as ``{slug: {manifest, files}}``."""
    roots = [paths.buddies_dir()] if folders is None else [Path(folder) for folder in folders]
    found: dict[str, dict] = {}
    total_bytes = 0
    for root in roots:
        try:
            if _is_link(root) or not root.is_dir():
                continue
            entries = sorted(root.iterdir(), key=lambda item: item.name.lower())
        except OSError:
            continue
        for folder in entries:
            if len(found) >= MAX_CUSTOM_BUDDIES:
                break
            try:
                if _is_link(folder) or not folder.is_dir():
                    continue
            except OSError:
                continue
            slug = clean_slug(folder.name)
            if not slug or slug in BUILTIN_KEYS or slug in found:
                continue
            manifest_path = folder / "buddy.json"
            try:
                if _is_link(manifest_path) or not manifest_path.is_file():
                    continue
                with manifest_path.open("rb") as handle:
                    raw = handle.read(MAX_BUDDY_MANIFEST_BYTES + 1)
            except OSError:
                continue
            if len(raw) > MAX_BUDDY_MANIFEST_BYTES:
                continue
            try:
                text = raw.decode("utf-8")
                parsed = json.loads(text)
            except (UnicodeError, ValueError, RecursionError, OverflowError):
                continue
            if not isinstance(parsed, dict):
                continue
            files: dict[str, bytes] = {}
            try:
                children = sorted(folder.iterdir(), key=lambda item: item.name.lower())
            except OSError:
                children = []
            for child in children:
                if len(files) >= MAX_BUDDY_FILES or total_bytes >= MAX_TOTAL_BUDDY_BYTES:
                    break
                if not _ART_NAME.fullmatch(child.name):
                    continue
                try:
                    if _is_link(child) or not child.is_file():
                        continue
                    with child.open("rb") as handle:
                        data = handle.read(MAX_BUDDY_FILE_BYTES + 1)
                except OSError:
                    continue
                if not data or len(data) > MAX_BUDDY_FILE_BYTES:
                    continue
                if total_bytes + len(data) > MAX_TOTAL_BUDDY_BYTES:
                    break
                files[child.name] = data
                total_bytes += len(data)
            found[slug] = {"manifest": text, "files": files}
    return found


def _encode_buddies(buddies: dict[str, dict]) -> dict[str, dict]:
    return {
        slug: {
            "manifest": entry["manifest"],
            "files": {
                name: base64.b64encode(data).decode("ascii")
                for name, data in entry["files"].items()
            },
        }
        for slug, entry in buddies.items()
    }


def build_backup(settings=None, buddy_folders: list[Path] | None = None) -> dict:
    """The complete, versioned backup document for the current user data."""
    settings = settings if settings is not None else settings_store.load_settings()
    raw = asdict(settings)
    user_settings = {
        key: value for key, value in raw.items() if key not in EXCLUDED_SETTINGS
    }
    return {
        "format": BACKUP_FORMAT,
        "format_version": BACKUP_FORMAT_VERSION,
        "app_version": VERSION,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "settings": user_settings,
        "custom_buddies": _encode_buddies(collect_custom_buddies(buddy_folders)),
    }


def _serialise(document: dict) -> bytes:
    try:
        text = json.dumps(document, indent=2, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise BackupError(f"The data could not be written as a backup: {exc}") from exc
    return text.encode("utf-8")


# ---------------------------------------------------------------------------
# Safe writing
# ---------------------------------------------------------------------------


def _atomic_write(path: Path, payload: bytes) -> None:
    if _is_link(path):
        raise BackupError("Refusing to write through a link.")
    temporary: Path | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, name = tempfile.mkstemp(
            prefix=f".{path.stem}-", suffix=".tmp", dir=str(path.parent)
        )
        temporary = Path(name)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
        os.replace(temporary, path)
    except OSError as exc:
        reason = exc.strerror or str(exc)
        raise BackupError(f"Could not write {path.name}: {reason}") from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def _next_backup_path(directory: Path, prefix: str, moment: datetime | None = None) -> Path:
    moment = moment or datetime.now()
    candidate = directory / f"{prefix}-{moment:%Y%m%d-%H%M%S}{BACKUP_SUFFIX}"
    counter = 1
    while candidate.exists():
        candidate = directory / (
            f"{prefix}-{moment:%Y%m%d-%H%M%S}-{counter}{BACKUP_SUFFIX}"
        )
        counter += 1
    return candidate


def export_backup(
    target: Path,
    settings=None,
    buddy_folders: list[Path] | None = None,
    *,
    overwrite: bool = False,
) -> Path:
    """Write a backup to ``target``. Never silently overwrites a file."""
    target = Path(target)
    if _is_link(target):
        raise BackupError("Refusing to write through a link.")
    if target.exists() and not overwrite:
        raise BackupError(
            "A file already exists at that location. Choose another name to keep it."
        )
    document = build_backup(settings, buddy_folders)
    _atomic_write(target, _serialise(document))
    return target


# ---------------------------------------------------------------------------
# Reading and validating an untrusted backup
# ---------------------------------------------------------------------------


def _reject_constant(value: str) -> float:
    raise ValueError(f"invalid JSON number: {value}")


def _parse_json(text: str) -> object:
    return json.loads(text, parse_constant=_reject_constant)


def read_backup(path: Path) -> dict:
    """Load and validate a backup file, returning decoded, bounded data."""
    path = Path(path)
    try:
        if _is_link(path) or not path.is_file():
            raise BackupError("The selected file is not a readable DeskCompy backup.")
        with path.open("rb") as handle:
            raw = handle.read(MAX_BACKUP_BYTES + 1)
    except OSError as exc:
        raise BackupError(f"Could not read the backup: {exc.strerror or exc}") from exc
    if len(raw) > MAX_BACKUP_BYTES:
        raise BackupError("That backup is larger than DeskCompy accepts (8 MB).")
    try:
        document = _parse_json(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError, OverflowError):
        raise BackupError("That file is not a valid DeskCompy backup: unreadable data.")
    if not isinstance(document, dict):
        raise BackupError("That file is not a valid DeskCompy backup.")
    if document.get("format") != BACKUP_FORMAT:
        raise BackupError("That file is not a DeskCompy backup (missing format marker).")
    version = document.get("format_version")
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise BackupError("That backup has an invalid format version.")
    if version > BACKUP_FORMAT_VERSION:
        raise BackupError(
            "That backup was made by a newer version of DeskCompy. Update DeskCompy and try again."
        )
    created = document.get("created")
    app_version = document.get("app_version")
    if not isinstance(created, str) or not isinstance(app_version, str):
        raise BackupError("That backup is missing its version or date information.")
    settings_raw = document.get("settings")
    if not isinstance(settings_raw, dict):
        raise BackupError("That backup has no valid settings section.")
    buddies_raw = document.get("custom_buddies", {})
    if not isinstance(buddies_raw, dict):
        raise BackupError("That backup has an invalid custom-buddy section.")
    if len(buddies_raw) > MAX_CUSTOM_BUDDIES:
        raise BackupError("That backup lists too many custom buddies.")

    buddies: dict[str, dict] = {}
    total_bytes = 0
    for slug, entry in buddies_raw.items():
        if not isinstance(slug, str) or clean_slug(slug) != slug or slug in BUILTIN_KEYS:
            raise BackupError("That backup contains an unsafe or reserved buddy name.")
        if not isinstance(entry, dict):
            raise BackupError("A custom buddy in that backup is not valid.")
        manifest = entry.get("manifest")
        if not isinstance(manifest, str):
            raise BackupError("A custom buddy in that backup has no manifest.")
        if len(manifest.encode("utf-8")) > MAX_BUDDY_MANIFEST_BYTES:
            raise BackupError("A custom buddy manifest in that backup is too large.")
        try:
            parsed_manifest = _parse_json(manifest)
        except (ValueError, RecursionError, OverflowError):
            raise BackupError("A custom buddy in that backup has an unreadable manifest.")
        if not isinstance(parsed_manifest, dict):
            raise BackupError("A custom buddy in that backup has an invalid manifest.")
        files_raw = entry.get("files", {})
        if not isinstance(files_raw, dict):
            raise BackupError("A custom buddy in that backup has an invalid art section.")
        if len(files_raw) > MAX_BUDDY_FILES:
            raise BackupError("A custom buddy in that backup has too many art files.")
        files: dict[str, bytes] = {}
        for name, encoded in files_raw.items():
            if not isinstance(name, str) or not _ART_NAME.fullmatch(name):
                raise BackupError(
                    "That backup contains a file name DeskCompy does not restore."
                )
            if not isinstance(encoded, str):
                raise BackupError("An art file in that backup is damaged.")
            try:
                data = base64.b64decode(encoded.encode("ascii"), validate=True)
            except (binascii.Error, UnicodeError, ValueError):
                raise BackupError("An art file in that backup is damaged.")
            if not data or len(data) > MAX_BUDDY_FILE_BYTES:
                raise BackupError("An art file in that backup is too large.")
            total_bytes += len(data)
            if total_bytes > MAX_TOTAL_BUDDY_BYTES:
                raise BackupError("The custom buddy art in that backup is too large.")
            files[name] = data
        buddies[slug] = {"manifest": manifest, "files": files}

    return {
        "format_version": version,
        "app_version": clean_text(app_version, 40, fallback="unknown"),
        "created": clean_text(created, 40, fallback="unknown"),
        "settings": settings_raw,
        "custom_buddies": buddies,
    }


def describe_backup(parsed: dict) -> dict:
    """A plain summary for the restore preview, derived through validation."""
    candidate = settings_store.settings_from_raw(parsed["settings"])
    streak_now, best = focus_history.streak(candidate.focus_log)
    earned = rewards.unlocked(
        candidate.focus_minutes_total, candidate.focus_sessions, streak_now
    )
    # Preview the accessory that restore will actually keep: an unearned
    # accessory is dropped, never advertised in the preview.
    equipped_key = rewards.owned_accessory(
        candidate.accessory,
        candidate.focus_minutes_total,
        candidate.focus_sessions,
        streak_now,
    )
    equipped = rewards.BY_KEY.get(equipped_key)
    equipped_label = (
        equipped.label
        if equipped is not None and equipped.key != rewards.NONE.key
        else "no accessory"
    )
    buddy_files = sum(
        len(entry["files"]) for entry in parsed["custom_buddies"].values()
    )
    return {
        "app_version": parsed["app_version"],
        "created": parsed["created"],
        "focus_sessions": candidate.focus_sessions,
        "focus_log_entries": len(candidate.focus_log),
        "focus_minutes_total": int(candidate.focus_minutes_total),
        "best_streak": best,
        "current_streak": streak_now,
        "wardrobe_unlocked": len(earned),
        "wardrobe_total": len(rewards.ACCESSORIES),
        "equipped": equipped_label,
        "custom_buddies": len(parsed["custom_buddies"]),
        "custom_buddy_files": buddy_files,
        "nickname": candidate.nickname,
    }


def preview_text(summary: dict) -> str:
    """Multi-line preview shown before a restore."""
    nickname = summary["nickname"]
    lines = [
        f"Backup made by DeskCompy {summary['app_version']} on {summary['created']}.",
        "",
        "This backup contains:",
        f"  · Focus log: {summary['focus_log_entries']} saved session"
        f"{'s' if summary['focus_log_entries'] != 1 else ''}"
        f" ({summary['focus_sessions']} completed, {summary['focus_minutes_total']} focus minutes)",
        f"  · Streaks: current {summary['current_streak']} days, best {summary['best_streak']} days",
        f"  · Wardrobe progress: {summary['wardrobe_unlocked']} of {summary['wardrobe_total']} pieces,"
        f" wearing {summary['equipped']}",
        f"  · Custom buddies: {summary['custom_buddies']}"
        f" ({summary['custom_buddy_files']} art file{'s' if summary['custom_buddy_files'] != 1 else ''})",
        "  · Preferences: buddy, nickname, intention, palette, coat, activity pin, music and performance settings",
    ]
    if nickname:
        lines.append(f"  · Saved nickname: {nickname}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Restore
# ---------------------------------------------------------------------------


def _load_settings(path: Path):
    return settings_store.load_settings(path)


def _rollback(entries: list[tuple[Path, bytes | None]]) -> None:
    for path, previous in reversed(entries):
        try:
            if previous is None:
                if path.exists() and not _is_link(path):
                    path.unlink(missing_ok=True)
            else:
                _atomic_write(path, previous)
        except Exception:
            log.warning("Rollback step failed for %s", path.name)


def _verify_restore(
    restored,
    parsed: dict,
    settings_path: Path,
    buddies_path: Path,
) -> list[str]:
    problems: list[str] = []
    reloaded = _load_settings(settings_path)
    for name in ("nickname", "focus_sessions", "focus_minutes_total", "accessory"):
        if getattr(reloaded, name) != getattr(restored, name):
            problems.append(name)
    if reloaded.focus_log != restored.focus_log:
        problems.append("focus_log")
    for slug in parsed["custom_buddies"]:
        manifest = buddies_path / slug / "buddy.json"
        try:
            if _is_link(manifest) or not manifest.is_file():
                problems.append(f"buddy:{slug}")
        except OSError:
            problems.append(f"buddy:{slug}")
    return problems


def restore_backup(
    parsed: dict,
    *,
    settings_target: Path | None = None,
    buddies_target: Path | None = None,
    make_safety_backup: bool = True,
) -> dict:
    """Apply a validated backup. Returns a small report.

    Current settings are saved to a pre-restore safety backup first. Restoring
    replaces the user-data settings, and adds or replaces custom buddies by
    folder id; unrelated existing custom buddies are kept. On any failure the
    previous settings and buddy files are put back.
    """
    if not isinstance(parsed, dict) or "settings" not in parsed:
        raise BackupError("No validated backup was provided.")
    custom_buddies = parsed.get("custom_buddies", {})
    if not isinstance(custom_buddies, dict):
        raise BackupError("No validated backup was provided.")
    # Resolve defaults through settings_store/paths at call time so tests and
    # alternate data folders follow the same hooks as the rest of the app.
    settings_path = (
        Path(settings_target)
        if settings_target is not None
        else Path(settings_store.settings_file())
    )
    buddies_path = (
        Path(buddies_target) if buddies_target is not None else paths.buddies_dir()
    )
    if _is_link(buddies_path) or (
        buddies_path.exists() and not buddies_path.is_dir()
    ):
        raise BackupError(
            "Restore stopped: the custom buddy folder is not a normal folder."
        )
    current = _load_settings(settings_path)

    safety_path: Path | None = None
    if make_safety_backup:
        safety_dir = settings_path.parent / "backups"
        try:
            safety_path = export_backup(
                _next_backup_path(safety_dir, "deskcompy-pre-restore"),
                settings=current,
                buddy_folders=[buddies_path],
                overwrite=False,
            )
        except BackupError as exc:
            raise BackupError(
                f"Could not save a safety backup first, so nothing was changed. {exc}"
            ) from exc

    restored = settings_store.settings_from_raw(parsed["settings"])
    raw_character = parsed["settings"].get("character")
    if (
        isinstance(raw_character, str)
        and clean_slug(raw_character) == raw_character
        and raw_character in custom_buddies
    ):
        restored.character = raw_character
    for name in EXCLUDED_SETTINGS:
        if hasattr(restored, name):
            setattr(restored, name, getattr(current, name))
    streak_now, _best = focus_history.streak(restored.focus_log)
    restored.accessory = rewards.owned_accessory(
        restored.accessory,
        restored.focus_minutes_total,
        restored.focus_sessions,
        streak_now,
    )

    rollback: list[tuple[Path, bytes | None]] = []

    def remember(path: Path) -> None:
        try:
            if _is_link(path) or not path.is_file():
                rollback.append((path, None))
            else:
                rollback.append((path, path.read_bytes()))
        except OSError:
            rollback.append((path, None))

    remember(settings_path)
    stale_by_slug: dict[str, list[Path]] = {}
    for slug, entry in custom_buddies.items():
        folder = buddies_path / slug
        try:
            if _is_link(folder) or (folder.exists() and not folder.is_dir()):
                raise BackupError(
                    "Restore stopped: a custom buddy folder is not a normal folder."
                )
        except OSError as exc:
            raise BackupError(f"Restore stopped: {exc.strerror or exc}") from exc
        remember(folder / "buddy.json")
        for name in entry["files"]:
            remember(folder / name)
        # A replaced custom buddy must not keep art from its previous version.
        stale: list[Path] = []
        if folder.is_dir():
            try:
                children = sorted(folder.iterdir(), key=lambda item: item.name.lower())
            except OSError:
                children = []
            for child in children:
                if child.name in entry["files"] or not _ART_NAME.fullmatch(child.name):
                    continue
                try:
                    if _is_link(child) or not child.is_file():
                        continue
                except OSError:
                    continue
                remember(child)
                stale.append(child)
        stale_by_slug[slug] = stale

    try:
        _atomic_write(settings_path, settings_store.dump_settings(restored).encode("utf-8"))
        if custom_buddies:
            try:
                buddies_path.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise BackupError(
                    f"Could not open the custom buddy folder: {exc.strerror or exc}"
                ) from exc
        for slug, entry in custom_buddies.items():
            folder = buddies_path / slug
            if _is_link(folder) or (folder.exists() and not folder.is_dir()):
                raise BackupError(
                    "Restore stopped: a custom buddy folder is not a normal folder."
                )
            _atomic_write(folder / "buddy.json", entry["manifest"].encode("utf-8"))
            for name, data in entry["files"].items():
                _atomic_write(folder / name, data)
            for old in stale_by_slug.get(slug, ()):
                old.unlink(missing_ok=True)
    except (OSError, BackupError) as exc:
        _rollback(rollback)
        if isinstance(exc, BackupError):
            raise BackupError(
                f"{exc} Your previous data was kept."
            ) from exc
        raise BackupError(
            "Restore failed, so your previous data was kept. "
            f"{exc.strerror or exc}"
        ) from exc

    problems = _verify_restore(restored, parsed, settings_path, buddies_path)
    if problems:
        _rollback(rollback)
        log.warning("Restore verification failed: %s", ", ".join(problems))
        raise BackupError(
            "Restore could not be verified, so your previous data was kept."
        )

    return {
        "settings_saved": True,
        "focus_sessions": restored.focus_sessions,
        "focus_log_entries": len(restored.focus_log),
        "custom_buddies_restored": len(custom_buddies),
        "safety_backup": str(safety_path) if safety_path is not None else "",
    }


# ---------------------------------------------------------------------------
# Automatic backups
# ---------------------------------------------------------------------------


def backup_directory(settings=None) -> Path:
    """The configured backup folder, or the per-user default."""
    settings = settings if settings is not None else settings_store.load_settings()
    raw = getattr(settings, "backup_dir", "")
    if isinstance(raw, str) and raw.strip():
        try:
            return Path(raw.strip())
        except (OSError, ValueError):
            pass
    return paths.config_dir() / "backups"


def auto_backup_due(settings, now: float | None = None) -> bool:
    """True when automatic backup is on and the last one is a day old."""
    if not bool(getattr(settings, "auto_backup", False)):
        return False
    moment = time.time() if now is None else float(now)
    last = getattr(settings, "last_backup", None)
    if isinstance(last, bool) or not isinstance(last, (int, float)):
        return True
    if not math.isfinite(last) or last <= 0:
        return True
    if last > moment + 300:
        # The clock moved back; do not block backups forever.
        return True
    return moment - last >= AUTO_BACKUP_INTERVAL_SECONDS


def prune_backups(directory: Path, keep: int) -> list[Path]:
    """Keep the newest ``keep`` automatic backups; never touch other files."""
    try:
        limit = max(1, min(MAX_KEEP, int(keep)))
    except (TypeError, ValueError):
        limit = DEFAULT_KEEP
    directory = Path(directory)
    try:
        candidates = sorted(
            (
                item
                for item in directory.glob(f"deskcompy-auto-*{BACKUP_SUFFIX}")
                if not _is_link(item) and item.is_file()
            ),
            key=lambda item: item.name,
            reverse=True,
        )
    except OSError:
        return []
    removed: list[Path] = []
    for old in candidates[limit:]:
        try:
            old.unlink()
            removed.append(old)
        except OSError:
            pass
    return removed


def run_auto_backup(
    settings=None,
    *,
    now: float | None = None,
    buddy_folders: list[Path] | None = None,
) -> Path | None:
    """Write one automatic backup, rotate old ones, and record the time.

    Any failure is logged and returns ``None``; the app keeps running and the
    user's settings are not marked as backed up.
    """
    settings = settings if settings is not None else settings_store.load_settings()
    directory = backup_directory(settings)
    try:
        keep = max(1, min(MAX_KEEP, int(getattr(settings, "backup_keep", DEFAULT_KEEP))))
    except (TypeError, ValueError):
        keep = DEFAULT_KEEP
    moment = time.time() if now is None else float(now)
    stamp = datetime.fromtimestamp(moment)
    try:
        directory.mkdir(parents=True, exist_ok=True)
        target = _next_backup_path(directory, "deskcompy-auto", stamp)
        export_backup(target, settings=settings, buddy_folders=buddy_folders, overwrite=False)
    except (OSError, BackupError) as exc:
        log.warning("Automatic backup failed: %s", exc)
        return None
    prune_backups(directory, keep)
    settings.last_backup = moment
    settings_store.save_settings(settings)
    return target
