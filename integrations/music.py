"""The Music environment's integration logic.

This module contains no Qt and no Windows import.  A backend (the real GSMTC
bridge, or a fake in tests) produces snapshots; this class applies the rules
that matter to users: which session wins when several are playing, how manual
selection behaves, when the environment counts as active, and what state the
Integration Manager displays.

Application profiles are data.  They are only added for identifiers that have
been observed on a real Windows installation; an unknown player still works
through the generic Windows media-session path.  No profile is a cloud API,
OAuth client, scraper, or downloaded plugin.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from safety import clean_text

from .base import (
    INTEGRATION_IDS,
    IntegrationDescriptor,
    IntegrationState,
    MediaBackend,
    MediaCapabilities,
    MediaSnapshot,
    PlaybackStatus,
    SessionSummary,
    Track,
)
from .environments import MUSIC

_log = logging.getLogger("lumen.integrations.music")

# Anything larger is rejected before an image decoder sees it.
MAX_ARTWORK_BYTES = 4 * 1024 * 1024
MAX_TITLE = 120
MAX_ARTIST = 90
MAX_ALBUM = 90
MAX_APP_NAME = 32
MAX_SESSION_ID = 200

# (backend, reason-if-none) — the real factory reports why GSMTC is missing.
BackendFactory = Callable[[], tuple[MediaBackend | None, str]]


@dataclass(frozen=True)
class AppProfile:
    """A verified local identity for a media player.

    Only identifiers confirmed against a running application belong here.
    Empty by default: the generic session integration does not pretend to know
    any application's AUMID.
    """

    session_id: str
    name: str
    notes: str = ""


PROFILES: tuple[AppProfile, ...] = ()

DESCRIPTOR = IntegrationDescriptor(
    id=INTEGRATION_IDS[0],
    name="Windows media sessions",
    description=(
        "Reads the media session Windows exposes and, where the player allows "
        "it, controls play/pause, previous and next."
    ),
    environment=MUSIC,
    service="Any application that publishes a Windows media session",
    detection="Windows Global System Media Transport Controls (GSMTC)",
    capabilities=(
        "track title, artist and album",
        "album artwork supplied by the player",
        "playback status changes",
        "play/pause, previous, next when the player enables them",
    ),
    permissions=(
        "local read access to Windows media-session metadata",
        "local playback-control commands, when enabled by the player",
    ),
    options=(
        "enabled",
        "automatic detection",
        "manual session selection",
        "application priority",
    ),
    events=("session list", "track change", "playback status", "availability"),
    actions=("play_pause", "previous", "next"),
)


def app_name_for(session_id: str, profiles: tuple[AppProfile, ...] = PROFILES) -> str:
    """A label for an app, derived from what Windows actually reported.

    A verified profile supplies the nicest name.  Otherwise the exposed
    session identifier is shortened for display (for example ``Brave`` or the
    last segment of a packaged app id).  This never claims that an app is
    supported, and it never invents an identifier.
    """
    folded = session_id.casefold()
    for profile in profiles:
        if profile.session_id.casefold() == folded:
            return profile.name
    candidate = clean_text(session_id, 120)
    if "!" in candidate:
        candidate = candidate.rsplit("!", 1)[-1]
    candidate = candidate.split("_", 1)[0]
    if "." in candidate:
        candidate = candidate.rsplit(".", 1)[-1]
    candidate = candidate.replace("_", " ").strip()
    return clean_text(candidate, MAX_APP_NAME) or "Media player"


def _status_of(value: object) -> PlaybackStatus:
    if isinstance(value, PlaybackStatus):
        return value
    if isinstance(value, str):
        try:
            return PlaybackStatus(value)
        except ValueError:
            return PlaybackStatus.UNKNOWN
    return PlaybackStatus.UNKNOWN


def _clean_snapshot(snapshot: MediaSnapshot) -> MediaSnapshot:
    """Bound every string and drop oversized or malformed artwork."""
    track = snapshot.track
    artwork = track.artwork
    if artwork is not None:
        try:
            if not artwork or len(artwork) > MAX_ARTWORK_BYTES:
                artwork = None
        except TypeError:
            artwork = None
    return replace(
        snapshot,
        session_id=clean_text(snapshot.session_id, MAX_SESSION_ID),
        app_name=clean_text(snapshot.app_name, MAX_APP_NAME) or "Media player",
        status=_status_of(snapshot.status),
        track=Track(
            title=clean_text(track.title, MAX_TITLE),
            artist=clean_text(track.artist, MAX_ARTIST),
            album=clean_text(track.album, MAX_ALBUM),
            artwork=artwork,
            artwork_key=clean_text(track.artwork_key, 160),
        ),
    )


class MusicIntegration:
    """Session selection, state and control gating for music."""

    def __init__(
        self,
        backend_factory: BackendFactory | None,
        *,
        enabled: bool = True,
        auto_detect: bool = True,
        manual_session: str = "",
        app_priority: list[str] | None = None,
        profiles: tuple[AppProfile, ...] = PROFILES,
    ) -> None:
        self._factory = backend_factory
        self._profiles = profiles
        self._enabled = bool(enabled)
        self._auto_detect = bool(auto_detect)
        self._manual_session = clean_text(manual_session, MAX_SESSION_ID)
        self._app_priority = list(app_priority or ())
        self._backend: MediaBackend | None = None
        self._accepting = False
        self._sessions: list[SessionSummary] = []
        self._current_session = ""
        self._selected = ""
        self._snapshot: MediaSnapshot | None = None
        self._state = IntegrationState.DISABLED if not enabled else IntegrationState.IDLE
        self._detail = (
            "Music integration is turned off."
            if not enabled
            else "Music integration is ready."
        )
        self._error = ""
        self.on_change: Callable[[], None] | None = None

    # --- descriptor and state -------------------------------------------

    @property
    def descriptor(self) -> IntegrationDescriptor:
        return DESCRIPTOR

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def auto_detect(self) -> bool:
        return self._auto_detect

    @property
    def state(self) -> IntegrationState:
        return self._state

    @property
    def detail(self) -> str:
        return self._detail

    @property
    def snapshot(self) -> MediaSnapshot | None:
        return self._snapshot

    @property
    def sessions(self) -> list[SessionSummary]:
        return list(self._sessions)

    @property
    def manual_session(self) -> str:
        return self._manual_session

    @property
    def selected_session(self) -> str:
        return self._selected

    @property
    def app_priority(self) -> list[str]:
        return list(self._app_priority)

    @property
    def running(self) -> bool:
        return self._backend is not None

    @property
    def waiting_for_manual(self) -> bool:
        return bool(self._manual_session) and not self._selected

    @property
    def active(self) -> bool:
        """Whether the Music environment has earned the buddy.

        Automatic detection must be on, or the user must have chosen a
        session manually.  Pausing keeps the environment present (the panel
        remains useful); the dance rules separately stop on pause.
        """
        if not self._enabled or self._snapshot is None:
            return False
        if not (self._auto_detect or self._manual_session):
            return False
        return self._snapshot.status in (PlaybackStatus.PLAYING, PlaybackStatus.PAUSED)

    # --- lifecycle -------------------------------------------------------

    def start(self) -> None:
        if not self._enabled:
            self._set_state(IntegrationState.DISABLED, "Music integration is turned off.")
            return
        if self._backend is not None:
            return
        if self._factory is None:
            self._set_state(
                IntegrationState.UNAVAILABLE,
                "No Windows media-session backend is available.",
            )
            return
        try:
            backend, reason = self._factory()
        except Exception:
            _log.exception("Media backend factory failed")
            backend, reason = None, "The Windows media-session backend could not start."
        if backend is None:
            _log.warning("Media integration unavailable: %s", reason)
            self._set_state(
                IntegrationState.UNAVAILABLE,
                reason or "Windows media sessions are not available here.",
            )
            return
        self._backend = backend
        self._accepting = True
        self._error = ""
        self._set_state(IntegrationState.IDLE, "Looking for a media session…")
        try:
            backend.start(
                on_snapshot=self._on_snapshot,
                on_sessions=self._on_sessions,
                on_error=self._on_error,
            )
        except Exception:
            _log.exception("Media backend start failed")
            # A backend that cannot start must not take the app down.
            try:
                backend.stop()
            except Exception:
                _log.debug("Media backend stop after failed start failed", exc_info=True)
            self._backend = None
            self._accepting = False
            self._set_state(
                IntegrationState.ERROR,
                "Windows media sessions could not be started.",
            )

    def stop(self) -> None:
        backend, self._backend = self._backend, None
        self._accepting = False
        self._error = ""
        self._selected = ""
        self._current_session = ""
        if backend is not None:
            try:
                backend.stop()
            except Exception:
                _log.debug("Media backend stop failed", exc_info=True)
        self._sessions = []
        self._snapshot = None
        self._state = (
            IntegrationState.IDLE if self._enabled else IntegrationState.DISABLED
        )
        self._detail = (
            "Music integration is ready."
            if self._enabled
            else "Music integration is turned off."
        )
        self._notify()

    def set_enabled(self, enabled: bool) -> None:
        enabled = bool(enabled)
        if enabled == self._enabled:
            return
        self._enabled = enabled
        if not enabled:
            self.stop()
            self._set_state(IntegrationState.DISABLED, "Music integration is turned off.")
        else:
            self._error = ""
            self._set_state(IntegrationState.IDLE, "Music integration is ready.")

    def configure(
        self,
        *,
        auto_detect: bool | None = None,
        manual_session: str | None = None,
        app_priority: list[str] | None = None,
    ) -> None:
        if auto_detect is not None:
            self._auto_detect = bool(auto_detect)
        if manual_session is not None:
            self._manual_session = clean_text(manual_session, MAX_SESSION_ID)
        if app_priority is not None:
            self._app_priority = list(app_priority)
        if self._sessions:
            self._choose_and_select()
        self._publish_state()
        self._notify()

    # --- backend callbacks ----------------------------------------------

    def _on_sessions(
        self, sessions: list[SessionSummary], current_session: str = ""
    ) -> None:
        if not self._accepting:
            return
        cleaned: list[SessionSummary] = []
        for session in sessions:
            session_id = clean_text(session.session_id, MAX_SESSION_ID)
            if not session_id:
                continue
            cleaned.append(
                replace(
                    session,
                    session_id=session_id,
                    app_name=app_name_for(session_id, self._profiles),
                    title=clean_text(session.title, MAX_TITLE),
                    status=_status_of(session.status),
                )
            )
        self._sessions = cleaned
        self._current_session = clean_text(current_session, MAX_SESSION_ID)
        self._choose_and_select()
        self._publish_state()
        self._notify()

    def _on_snapshot(self, snapshot: MediaSnapshot | None) -> None:
        if not self._accepting:
            _log.debug("Snapshot ignored: not accepting")
            return
        if snapshot is None:
            _log.info("Music snapshot cleared")
            self._snapshot = None
            self._publish_state()
            self._notify()
            return
        cleaned = replace(
            _clean_snapshot(snapshot),
            app_name=app_name_for(snapshot.session_id, self._profiles),
        )
        _log.info(
            "Music snapshot received: aumid=%s status=%s title=%s artist=%s album=%s artwork=%s",
            cleaned.session_id,
            cleaned.status.value,
            bool(cleaned.track.title),
            bool(cleaned.track.artist),
            bool(cleaned.track.album),
            bool(cleaned.track.artwork),
        )
        # A manual choice is a promise.  Do not accept a different session
        # just because the backend fell back to the system's current one.
        if self._manual_session and (
            cleaned.session_id.casefold() != self._manual_session.casefold()
        ):
            _log.info(
                "Music snapshot rejected by manual selection: aumid=%s",
                cleaned.session_id,
            )
            self._snapshot = None
            self._publish_state()
            self._notify()
            return
        if not cleaned.session_id:
            self._snapshot = None
        else:
            self._snapshot = cleaned
        self._publish_state()
        self._notify()

    def _on_error(self, message: str) -> None:
        if not self._accepting:
            return
        _log.warning("Music integration error: %s", message)
        self._error = clean_text(message, 160) or "The media session became unavailable."
        self._snapshot = None
        # The worker has stopped.  Drop the reference so opening a music
        # surface can retry with a fresh worker; this also prevents an
        # automatic restart loop on a permanently broken system.
        self._backend = None
        self._accepting = False
        self._set_state(IntegrationState.ERROR, self._error)

    # --- selection -------------------------------------------------------

    def _choose_and_select(self) -> None:
        choice = self._choose_session()
        if choice != self._selected:
            # A different session starts clean; the next snapshot fills it in.
            self._snapshot = None
        self._selected = choice
        if self._backend is not None:
            try:
                self._backend.select_session(choice)
            except Exception:
                _log.exception("Media session selection failed")
                self._error = "The media session could not be selected."
        if not choice:
            self._snapshot = None

    def _choose_session(self) -> str:
        if not self._sessions:
            return ""
        # A manual choice is a promise: if that app is not running, wait for
        # it instead of silently switching the user to something else.
        if self._manual_session:
            folded = self._manual_session.casefold()
            for session in self._sessions:
                if session.session_id.casefold() == folded:
                    return session.session_id
            return ""
        by_id = {session.session_id: session for session in self._sessions}
        for wanted in self._app_priority:
            session = by_id.get(wanted)
            if session is not None and session.status is PlaybackStatus.PLAYING:
                return session.session_id
        current = getattr(self, "_current_session", "")
        if current:
            session = by_id.get(current)
            if session is not None and session.status in (
                PlaybackStatus.PLAYING,
                PlaybackStatus.PAUSED,
            ):
                return session.session_id
        for status in (PlaybackStatus.PLAYING, PlaybackStatus.PAUSED):
            for session in self._sessions:
                if session.status is status:
                    return session.session_id
        return self._sessions[0].session_id

    # --- controls --------------------------------------------------------

    def command(self, action: str) -> bool:
        """Send a control command only when the player supports it."""
        if action not in ("play_pause", "previous", "next"):
            return False
        snapshot = self._snapshot
        backend = self._backend
        if snapshot is None or backend is None:
            return False
        capabilities: MediaCapabilities = snapshot.capabilities
        if not getattr(capabilities, action, False):
            return False
        try:
            backend.command(action)
            return True
        except Exception:
            self._error = "The player did not accept that command."
            self._set_state(IntegrationState.ERROR, self._error)
            return False

    def refresh(self) -> None:
        if self._backend is not None:
            try:
                self._backend.refresh()
            except Exception:
                _log.debug("Media refresh failed", exc_info=True)

    # --- internals -------------------------------------------------------

    def _publish_state(self) -> None:
        snapshot = self._snapshot
        if snapshot is None:
            if self._error:
                self._set_state(IntegrationState.ERROR, self._error)
            elif self.waiting_for_manual:
                self._set_state(
                    IntegrationState.IDLE,
                    "Waiting for the selected player to start.",
                )
            elif self._sessions:
                self._set_state(IntegrationState.CONNECTED, "A media session is available.")
            else:
                self._set_state(IntegrationState.IDLE, "No media session is playing.")
            return
        self._error = ""
        app = snapshot.app_name
        if snapshot.status is PlaybackStatus.PLAYING:
            self._set_state(IntegrationState.PLAYING, f"Playing · {app}")
        elif snapshot.status is PlaybackStatus.PAUSED:
            self._set_state(IntegrationState.PAUSED, f"Paused · {app}")
        elif snapshot.status is PlaybackStatus.STOPPED:
            self._set_state(IntegrationState.CONNECTED, f"Stopped · {app}")
        else:
            self._set_state(IntegrationState.CONNECTED, f"Connected · {app}")

    def _set_state(self, state: IntegrationState, detail: str) -> None:
        changed = state is not self._state or detail != self._detail
        if changed:
            _log.info("Music state: %s -> %s (%s)", self._state.value, state.value, detail)
        self._state = state
        self._detail = detail
        if changed:
            self._notify()

    def _notify(self) -> None:
        callback = self.on_change
        if callback is not None:
            try:
                callback()
            except Exception:
                # A UI listener must never break the integration.
                _log.exception("Music change listener failed")


def make_snapshot(
    *,
    session_id: str,
    status: PlaybackStatus | str,
    title: str = "",
    artist: str = "",
    album: str = "",
    artwork: bytes | None = None,
    play_pause: bool = False,
    next_track: bool = False,
    previous: bool = False,
    app_name: str | None = None,
) -> MediaSnapshot:
    """Small helper used by tests and by the backend's normalisation."""
    return MediaSnapshot(
        session_id=clean_text(session_id, MAX_SESSION_ID),
        app_name=clean_text(app_name or app_name_for(session_id), MAX_APP_NAME),
        status=_status_of(status),
        track=Track(
            title=clean_text(title, MAX_TITLE),
            artist=clean_text(artist, MAX_ARTIST),
            album=clean_text(album, MAX_ALBUM),
            artwork=artwork,
            artwork_key=f"{title}|{artist}|{album}"[:160],
        ),
        capabilities=MediaCapabilities(
            play_pause=bool(play_pause),
            next=bool(next_track),
            previous=bool(previous),
        ),
    )


def capability_map(snapshot: MediaSnapshot | None) -> dict[str, bool]:
    if snapshot is None:
        return {"play_pause": False, "previous": False, "next": False}
    caps: MediaCapabilities = snapshot.capabilities
    return {
        "play_pause": caps.play_pause,
        "previous": caps.previous,
        "next": caps.next,
    }


def describe_sessions(sessions: list[SessionSummary]) -> list[dict[str, Any]]:
    """Plain dicts for UI code that would rather not import dataclasses."""
    return [
        {
            "id": session.session_id,
            "name": session.app_name,
            "status": session.status.value,
            "title": session.title,
            "current": session.is_current,
        }
        for session in sessions
    ]
