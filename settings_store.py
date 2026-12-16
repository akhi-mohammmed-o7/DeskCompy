"""Small JSON memory for perch position, rituals, and the day's glimmer."""

from __future__ import annotations

import json
import logging
import math
import os
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

import focus_history
from activity import CHILL, GAMING, STUDY, WORK
from integrations.environments import (
    DEFAULT_ENVIRONMENT_PRIORITY,
    IMPLEMENTED_ENVIRONMENTS,
    normalise_app_priority,
    normalise_priority,
)
from characters import CHARACTERS, DEFAULT_CHARACTER
from paths import settings_file
from rewards import ACCESSORY_KEYS, DEFAULT_ACCESSORY
from safety import clean_text
from sysmon import normalise_metrics
from theme import AMBER, COAT_LABELS, NATURAL, PALETTES

SCHEMA_VERSION = 4

# A hand-edited or corrupted settings file must never turn startup into a
# memory or recursion problem. Real files are only a few kilobytes.
MAX_SETTINGS_BYTES = 128 * 1024
MAX_COORD = 1_000_000
MAX_GLIMMER_SECONDS = 10 * 365 * 24 * 60 * 60
MAX_FOCUS_MINUTES_TOTAL = 100_000_000.0
MAX_FOCUS_SESSIONS = 10_000_000
MAX_EPOCH = 10_000_000_000.0
MAX_HISTORY_ENTRIES = 64
MAX_BACKUP_KEEP = 50
MAX_BACKUP_DIR = 400


@dataclass
class Settings:
    x: int | None = None
    y: int | None = None
    water_enabled: bool = False
    next_water_epoch: float | None = None
    muted: bool = False
    intention: str = ""
    click_through: bool = False
    palette: str = AMBER
    glimmer_date: str = ""
    glimmer_seconds: float = 0.0
    # ISO date -> seconds finished on that day.
    history: dict[str, float] = field(default_factory=dict)
    # Dim the desktop while a focus timer runs. Never a standing state.
    dim_focus: bool = True
    # Which buddy is perched: a built-in or a custom folder id.
    character: str = DEFAULT_CHARACTER
    # What the plate and bubble call them. Blank keeps the buddy's own name.
    nickname: str = ""
    # quiet / balanced / chatty: how often small talk appears.
    chatter: str = "balanced"
    idle_animations: bool = True
    mirror_particles: bool = True
    auto_talk: bool = False
    # Start with Windows. The registry entry, not this flag, is the truth.
    launch_at_start: bool = False
    # "auto" lets the rhythm decide; anything else is a deliberate pin.
    activity_pin: str = "auto"
    # Coat colour mixed into the buddy's own palette.
    coat: str = NATURAL
    # Equipped accessory id; only an earned one is ever drawn.
    accessory: str = DEFAULT_ACCESSORY
    # Last chosen focus length, and the reward ledger.
    focus_minutes: int = 25
    focus_sessions: int = 0
    focus_minutes_total: float = 0.0
    # Finished sessions as "YYYY-MM-DDTHH:MM|minutes"; drives the log and streaks.
    focus_log: list[str] = field(default_factory=list)
    # --- App Environments & Integrations ---------------------------------
    # Music integration and environment behaviour.  These are additive: an
    # older settings file simply gets the defaults.
    music_enabled: bool = True
    music_auto_detect: bool = True
    # "auto" follows playback, "on" sways whenever Music is primary, "off"
    # never dances.  Manual override of the automatic reaction.
    music_dance: str = "auto"
    music_manual_session: str = ""
    music_widget_open: bool = False
    music_widget_x: int | None = None
    music_widget_y: int | None = None
    # "" means automatic environment selection.
    environment_manual: str = ""
    environment_reactions: bool = True
    environment_priority: list[str] = field(
        default_factory=lambda: list(DEFAULT_ENVIRONMENT_PRIORITY)
    )
    # Preferred media applications when several sessions are active.
    app_priority: list[str] = field(default_factory=list)
    # --- Performance indicators (schema 4) --------------------------------
    # Up to two metric keys shown on the perch plate; empty means off.
    perf_metrics: list[str] = field(default_factory=list)
    # --- Backup & Restore (schema 4) --------------------------------------
    auto_backup: bool = False
    # Empty means the default per-user backups folder.
    backup_dir: str = ""
    backup_keep: int = 5
    # Epoch seconds of the last automatic backup, or None.
    last_backup: float | None = None

    def save(self) -> None:
        save_settings(self)


def dump_settings(settings: Settings) -> str:
    """The exact JSON text written for these settings (schema-tagged)."""
    data = asdict(settings)
    data["schema_version"] = SCHEMA_VERSION
    return json.dumps(data, indent=2, allow_nan=False)


def save_settings(settings: Settings, path: Path | None = None) -> bool:
    """Write settings atomically. Returns False (and logs) on failure."""
    target = settings_file() if path is None else Path(path)
    try:
        payload = dump_settings(settings)
    except (TypeError, ValueError) as exc:
        logging.getLogger("lumen").warning("Could not encode settings: %s", exc)
        return False
    temporary: Path | None = None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        # A unique, already-open temp file avoids following a predictable
        # .json.tmp symlink planted beside the settings file.
        descriptor, name = tempfile.mkstemp(
            prefix=f".{target.stem}-", suffix=".tmp", dir=str(target.parent)
        )
        temporary = Path(name)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(payload)
        os.replace(temporary, target)
        return True
    except (OSError, ValueError) as exc:
        logging.getLogger("lumen").warning("Could not save settings: %s", exc)
        return False
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def _finite_number(value: object) -> float | None:
    """A real, finite JSON number; reject bools, NaN, and infinity."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _opt_int(value: object, *, minimum: int | None = None, maximum: int | None = None) -> int | None:
    number = _finite_number(value)
    if number is None:
        return None
    if minimum is not None and number < minimum:
        return None
    if maximum is not None and number > maximum:
        return None
    return int(number)


def _opt_float(value: object, *, minimum: float | None = None, maximum: float | None = None) -> float | None:
    number = _finite_number(value)
    if number is None:
        return None
    if minimum is not None and number < minimum:
        return None
    if maximum is not None and number > maximum:
        return None
    return number


def _reject_constant(value: str) -> float:
    """JSON's NaN/Infinity extensions are not valid settings values."""
    raise ValueError(f"invalid JSON number: {value}")


def _valid_day(value: object) -> str:
    if not isinstance(value, str) or len(value) != 10:
        return ""
    try:
        date.fromisoformat(value)
    except ValueError:
        return ""
    return value


def settings_from_raw(raw: object) -> Settings:
    """Validate an untrusted decoded settings object (file or backup)."""
    if not isinstance(raw, dict):
        return Settings()

    settings = Settings()
    settings.x = _opt_int(raw.get("x"), minimum=-MAX_COORD, maximum=MAX_COORD)
    settings.y = _opt_int(raw.get("y"), minimum=-MAX_COORD, maximum=MAX_COORD)
    if isinstance(raw.get("water_enabled"), bool):
        settings.water_enabled = raw["water_enabled"]
    settings.next_water_epoch = _opt_float(
        raw.get("next_water_epoch"), minimum=0.0, maximum=MAX_EPOCH
    )
    if isinstance(raw.get("muted"), bool):
        settings.muted = raw["muted"]
    if isinstance(raw.get("intention"), str):
        settings.intention = clean_text(raw["intention"], 80)
    if isinstance(raw.get("click_through"), bool):
        settings.click_through = raw["click_through"]
    palette = raw.get("palette")
    if isinstance(palette, str) and palette in PALETTES:
        settings.palette = palette
    settings.glimmer_date = _valid_day(raw.get("glimmer_date"))
    glimmer = _opt_float(
        raw.get("glimmer_seconds"), minimum=0.0, maximum=MAX_GLIMMER_SECONDS
    )
    if glimmer is not None:
        settings.glimmer_seconds = glimmer
    history = raw.get("history")
    if isinstance(history, dict):
        clean: dict[str, float] = {}
        for index, (key, value) in enumerate(history.items()):
            if index >= MAX_HISTORY_ENTRIES:
                break
            day = _valid_day(key)
            seconds = _opt_float(value, minimum=0.0, maximum=MAX_GLIMMER_SECONDS)
            if day and seconds is not None:
                clean[day] = seconds
        settings.history = dict(sorted(clean.items())[-14:])
    # Older builds had a standing "dim the lights" switch. Dimming is now
    # tied to the focus timer, so a saved veil only means "keep dimming".
    if isinstance(raw.get("dim_focus"), bool):
        settings.dim_focus = raw["dim_focus"]
    elif isinstance(raw.get("veil"), bool) and raw["veil"]:
        settings.dim_focus = True
    character = raw.get("character")
    if isinstance(character, str) and character in CHARACTERS:
        settings.character = character
    nickname = raw.get("nickname")
    if isinstance(nickname, str):
        settings.nickname = clean_text(nickname, 16)
    chatter = raw.get("chatter")
    if isinstance(chatter, str) and chatter in ("quiet", "balanced", "chatty"):
        settings.chatter = chatter
    for field_name in ("idle_animations", "mirror_particles", "launch_at_start"):
        if isinstance(raw.get(field_name), bool):
            setattr(settings, field_name, raw[field_name])
    # Ambient lines were enabled by default in early builds. Turn that legacy
    # default off once; an explicit opt-in in newer settings is respected.
    schema_version = raw.get("schema_version", 1)
    if (
        isinstance(schema_version, int)
        and not isinstance(schema_version, bool)
        and schema_version >= 2
    ):
        if isinstance(raw.get("auto_talk"), bool):
            settings.auto_talk = raw["auto_talk"]
    pin = raw.get("activity_pin")
    if pin in ("auto", STUDY, GAMING, WORK, CHILL):
        settings.activity_pin = pin
    coat = raw.get("coat")
    if isinstance(coat, str) and coat in COAT_LABELS:
        settings.coat = coat
    accessory = raw.get("accessory")
    if isinstance(accessory, str) and accessory in ACCESSORY_KEYS:
        settings.accessory = accessory
    focus_minutes = _opt_int(
        raw.get("focus_minutes"), minimum=-MAX_COORD, maximum=MAX_COORD
    )
    if focus_minutes is not None:
        settings.focus_minutes = max(5, min(60, focus_minutes))
    sessions = _opt_int(
        raw.get("focus_sessions"), minimum=0, maximum=MAX_FOCUS_SESSIONS
    )
    if sessions is not None:
        settings.focus_sessions = sessions
    total = _opt_float(
        raw.get("focus_minutes_total"),
        minimum=0.0,
        maximum=MAX_FOCUS_MINUTES_TOTAL,
    )
    if total is not None:
        settings.focus_minutes_total = total
    log = raw.get("focus_log")
    if isinstance(log, list):
        clean_log = [
            item
            for item in log[-focus_history.MAX_ENTRIES:]
            if isinstance(item, str) and focus_history.parse(item) is not None
        ]
        settings.focus_log = clean_log

    # --- App Environments & Integrations ---------------------------------
    for field_name in (
        "music_enabled",
        "music_auto_detect",
        "music_widget_open",
        "environment_reactions",
    ):
        if isinstance(raw.get(field_name), bool):
            setattr(settings, field_name, raw[field_name])
    dance = raw.get("music_dance")
    if dance in ("auto", "on", "off"):
        settings.music_dance = dance
    if isinstance(raw.get("music_manual_session"), str):
        settings.music_manual_session = clean_text(
            raw["music_manual_session"], 200
        )
    settings.music_widget_x = _opt_int(
        raw.get("music_widget_x"), minimum=-MAX_COORD, maximum=MAX_COORD
    )
    settings.music_widget_y = _opt_int(
        raw.get("music_widget_y"), minimum=-MAX_COORD, maximum=MAX_COORD
    )
    manual_environment = raw.get("environment_manual")
    if isinstance(manual_environment, str) and manual_environment in IMPLEMENTED_ENVIRONMENTS:
        settings.environment_manual = manual_environment
    settings.environment_priority = normalise_priority(
        raw.get("environment_priority")
    )
    settings.app_priority = normalise_app_priority(raw.get("app_priority"))

    # --- Performance indicators (schema 4) --------------------------------
    settings.perf_metrics = normalise_metrics(raw.get("perf_metrics"))

    # --- Backup & Restore (schema 4) --------------------------------------
    if isinstance(raw.get("auto_backup"), bool):
        settings.auto_backup = raw["auto_backup"]
    backup_dir = raw.get("backup_dir")
    if isinstance(backup_dir, str):
        settings.backup_dir = clean_text(backup_dir, MAX_BACKUP_DIR)
    keep = _opt_int(raw.get("backup_keep"), minimum=1, maximum=MAX_BACKUP_KEEP)
    if keep is not None:
        settings.backup_keep = keep
    settings.last_backup = _opt_float(
        raw.get("last_backup"), minimum=0.0, maximum=MAX_EPOCH
    )
    return settings


def load_settings(path: Path | None = None) -> Settings:
    target = settings_file() if path is None else Path(path)
    try:
        # Bounded read: a file that grows after a stat() check cannot make the
        # parser allocate unbounded memory.
        with target.open("rb") as handle:
            payload = handle.read(MAX_SETTINGS_BYTES + 1)
        if len(payload) > MAX_SETTINGS_BYTES:
            return Settings()
        raw = json.loads(
            payload.decode("utf-8"),
            parse_constant=_reject_constant,
        )
    except (OSError, ValueError, UnicodeError, RecursionError, OverflowError):
        return Settings()
    return settings_from_raw(raw)
