"""Shared types for DeskCompy's environment integrations.

This module is deliberately free of Qt and of any Windows-specific import so
it can be exercised on every platform and every supported Python version.  The
buddy window talks to an :class:`IntegrationManager`; an integration (today:
Windows media sessions) owns the platform details and reports immutable
snapshots back through callbacks.

Nothing here executes downloaded code, scans processes, or reads files.  The
only data an integration may surface is what the operating system already
offers through a documented local API.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class PlaybackStatus(str, Enum):
    """The states a media session can be in, normalised across players."""

    PLAYING = "playing"
    PAUSED = "paused"
    STOPPED = "stopped"
    UNKNOWN = "unknown"


class IntegrationState(str, Enum):
    """A user-facing lifecycle state for one integration."""

    DISABLED = "disabled"
    UNAVAILABLE = "unavailable"
    IDLE = "idle"
    CONNECTED = "connected"
    PLAYING = "playing"
    PAUSED = "paused"
    ERROR = "error"


@dataclass(frozen=True)
class MediaCapabilities:
    """What the connected player says it can do right now.

    These values come from the Operating System's playback-controls object,
    not from assumptions about a particular application.  A control that is
    not enabled here must never be shown as functional.
    """

    play_pause: bool = False
    next: bool = False
    previous: bool = False
    stop: bool = False

    @property
    def any(self) -> bool:
        return self.play_pause or self.next or self.previous or self.stop


@dataclass(frozen=True)
class Track:
    """Bounded, cleaned metadata for the current track."""

    title: str = ""
    artist: str = ""
    album: str = ""
    artwork: bytes | None = None
    # A short, non-reversible key used to know when artwork must be re-read.
    artwork_key: str = ""


@dataclass(frozen=True)
class MediaSnapshot:
    """One immutable look at the connected media session."""

    session_id: str
    app_name: str
    status: PlaybackStatus
    track: Track = Track()
    capabilities: MediaCapabilities = MediaCapabilities()
    updated_at: float = 0.0

    @property
    def playing(self) -> bool:
        return self.status is PlaybackStatus.PLAYING

    @property
    def paused(self) -> bool:
        return self.status is PlaybackStatus.PAUSED


@dataclass(frozen=True)
class SessionSummary:
    """A media session that can be offered for manual connection."""

    session_id: str
    app_name: str
    status: PlaybackStatus
    title: str = ""
    is_current: bool = False


@dataclass(frozen=True)
class IntegrationDescriptor:
    """The user-visible contract of an integration.

    Kept as data so the Integration Manager can list built-ins without
    knowing anything about their implementation, and so a future integration
    cannot quietly omit required information.
    """

    id: str
    name: str
    description: str
    environment: str
    service: str
    detection: str
    capabilities: tuple[str, ...]
    permissions: tuple[str, ...]
    options: tuple[str, ...]
    events: tuple[str, ...]
    actions: tuple[str, ...]
    implemented: bool = True


class MediaBackend(Protocol):
    """Platform bridge used by the music integration.

    Callbacks are invoked from the backend's worker thread.  The manager is
    responsible for moving the result onto the Qt thread; the backend never
    touches widgets.
    """

    def start(self, *, on_snapshot, on_sessions, on_error) -> None:
        ...

    def stop(self) -> None:
        ...

    def select_session(self, session_id: str) -> None:
        ...

    def command(self, action: str) -> None:
        ...

    def refresh(self) -> None:
        ...


class AudioAnalysisProvider(Protocol):
    """Reserved seam for a future, explicitly opt-in audio feature.

    No implementation ships today.  DeskCompy does not capture audio, detect
    beats, synthesise songs, or claim that such analysis works universally.
    """

    def start(self) -> None:
        ...

    def stop(self) -> None:
        ...

    def level(self) -> float:
        ...


# Known built-in integration ids.  Settings validation uses this tuple so a
# hand-edited settings file cannot invent a disabled integration.
INTEGRATION_IDS: tuple[str, ...] = ("windows-media",)
