"""Windows GSMTC backend for the Music environment.

A daemon thread runs a small asyncio loop around the Windows Runtime media
APIs.  It never touches Qt, never inspects processes or windows, and never
writes metadata to disk or the log.  Every call is time-limited, and any
failure is converted into a short, metadata-free message for the Integration
Manager.

The pinned PyWinRT 3.2.1 packages support Python 3.10 through 3.13.  On
non-Windows systems, or when the optional packages are absent, the factory
returns ``(None, reason)`` and the rest of DeskCompy is unaffected.
"""

from __future__ import annotations

import asyncio
import logging
import sys
import time
from collections import OrderedDict
from threading import Event, Lock, Thread, current_thread
from typing import Any

from safety import clean_text

from .base import MediaSnapshot, PlaybackStatus, SessionSummary, Track
from .music import MAX_ALBUM, MAX_APP_NAME, MAX_ARTIST, MAX_SESSION_ID, MAX_TITLE

_log = logging.getLogger("lumen.integrations.media")

REQUEST_TIMEOUT = 4.0
CALL_TIMEOUT = 3.0
ARTWORK_TIMEOUT = 3.0
ARTWORK_LIMIT = 4 * 1024 * 1024
POLL_SECONDS = 1.0
MAX_ARTWORK_CACHE = 6
MAX_CONSECUTIVE_FAILURES = 3


def _unavailable_reason() -> str:
    if sys.platform != "win32":
        return "Windows media sessions are only available on Windows."
    try:
        import winrt.windows.foundation  # noqa: F401
        import winrt.windows.foundation.collections  # noqa: F401
        import winrt.windows.media.control  # noqa: F401
        import winrt.windows.storage.streams  # noqa: F401
    except Exception:
        return "The optional Windows media-session packages are not installed."
    return ""


def create_backend() -> tuple["WinRTMediaBackend | None", str]:
    """Return a ready backend, or why one cannot be created."""
    reason = _unavailable_reason()
    if reason:
        _log.warning("Media backend unavailable: %s", reason)
        return None, reason
    _log.info("Media backend created")
    return WinRTMediaBackend(), ""


class WinRTMediaBackend:
    """A polling bridge to Global System Media Transport Controls."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._pending: list[tuple[str, str]] = []
        self._selected = ""
        self._stop = Event()
        self._refresh = Event()
        self._thread: Thread | None = None
        self._on_snapshot = None
        self._on_sessions = None
        self._on_error = None
        self._last_sessions_key: tuple[Any, ...] | None = None
        self._last_snapshot_key: tuple[Any, ...] | None = None
        self._track_key = ""
        self._title_by_id: dict[str, str] = {}
        self._chosen_id = ""
        self._artwork: OrderedDict[str, bytes | None] = OrderedDict()

    # --- public API ------------------------------------------------------

    def start(self, *, on_snapshot, on_sessions, on_error) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._on_snapshot = on_snapshot
        self._on_sessions = on_sessions
        self._on_error = on_error
        self._stop = Event()
        self._thread = Thread(
            target=self._run, name="deskcompy-media", daemon=True
        )
        self._thread.start()
        _log.info("Media worker started")

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)
            if thread.is_alive():
                _log.warning("Media worker did not stop within 2 seconds")
        with self._lock:
            self._pending.clear()
        _log.info("Media worker stopped")

    def select_session(self, session_id: str) -> None:
        with self._lock:
            self._selected = clean_text(session_id, MAX_SESSION_ID)

    def command(self, action: str) -> None:
        if action not in ("play_pause", "previous", "next"):
            return
        with self._lock:
            self._pending.append(("command", action))

    def refresh(self) -> None:
        self._refresh.set()

    # --- worker ----------------------------------------------------------

    def _run(self) -> None:
        _log.info("Media worker thread running (thread=%s)", current_thread().name)
        try:
            asyncio.run(self._main())
        except Exception:
            _log.exception("Media worker stopped unexpectedly")
            # Never include exception text: it can contain player metadata.
            self._failure("Windows media sessions stopped unexpectedly.")
        _log.info("Media worker loop finished")

    async def _main(self) -> None:
        _log.info("Media asyncio loop started")
        try:
            from winrt.windows.media.control import (
                GlobalSystemMediaTransportControlsSessionManager as Manager,
            )
        except Exception:
            _log.exception("WinRT media control package import failed")
            self._failure("The Windows media-session package is not available.")
            return
        try:
            manager = await asyncio.wait_for(
                Manager.request_async(), timeout=REQUEST_TIMEOUT
            )
        except Exception:
            _log.exception("GSMTC session manager request failed")
            self._failure("Windows media sessions are not available.")
            return
        _log.info("GSMTC session manager acquired")

        failures = 0
        next_poll = 0.0
        while not self._stop.is_set():
            if self._refresh.is_set():
                self._refresh.clear()
                next_poll = 0.0
            now = time.monotonic()
            if now >= next_poll:
                try:
                    await self._poll(manager)
                    failures = 0
                except Exception:
                    failures += 1
                    _log.exception("Media poll failed (consecutive=%d)", failures)
                    if failures >= MAX_CONSECUTIVE_FAILURES:
                        self._failure("Windows media session access failed.")
                        return
                next_poll = time.monotonic() + POLL_SECONDS
            for _ in range(10):
                if self._stop.is_set():
                    return
                await asyncio.sleep(0.1)

    async def _poll(self, manager) -> None:
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
        )

        try:
            sessions = list(manager.get_sessions())
        except Exception:
            _log.exception("GSMTC get_sessions failed")
            sessions = []
        try:
            current = manager.get_current_session()
        except Exception:
            _log.exception("GSMTC get_current_session failed")
            current = None
        current_id = clean_text(
            getattr(current, "source_app_user_model_id", "") or "", MAX_SESSION_ID
        )
        _log.debug(
            "GSMTC poll: sessions=%d current=%s",
            len(sessions),
            current_id or "none",
        )

        summaries: list[SessionSummary] = []
        selected = ""
        with self._lock:
            selected = self._selected
        live_ids: set[str] = set()
        for session in sessions:
            session_id = clean_text(
                getattr(session, "source_app_user_model_id", "") or "",
                MAX_SESSION_ID,
            )
            if not session_id:
                _log.debug("GSMTC session skipped: empty AUMID")
                continue
            live_ids.add(session_id)
            status = self._status(session, Status)
            title = self._title_by_id.get(session_id, "")
            summaries.append(
                SessionSummary(
                    session_id=session_id,
                    app_name="Media player",
                    status=status,
                    title=title,
                    is_current=session_id == current_id,
                )
            )

        if len(self._title_by_id) > 32:
            self._title_by_id = {
                key: value
                for key, value in self._title_by_id.items()
                if key in live_ids
            }
        key = tuple(
            (s.session_id, s.status.value, s.is_current) for s in summaries
        )
        if key != self._last_sessions_key:
            self._last_sessions_key = key
            _log.info(
                "GSMTC sessions changed: count=%d aumids=%s current=%s",
                len(summaries),
                [s.session_id for s in summaries],
                current_id or "none",
            )
            self._emit(self._on_sessions, summaries, current_id)

        chosen_id = self._choose(summaries, selected, current_id)
        if chosen_id != self._chosen_id:
            self._chosen_id = chosen_id
            # Never reuse the previous session's artwork for a new session,
            # even if both report the same (or empty) track metadata.
            self._track_key = ""
            _log.info("GSMTC selected session: %s", chosen_id or "none")
        session = next(
            (
                item
                for item in sessions
                if clean_text(
                    getattr(item, "source_app_user_model_id", "") or "",
                    MAX_SESSION_ID,
                )
                == chosen_id
            ),
            None,
        )
        if not chosen_id or session is None:
            self._track_key = ""
            if self._last_snapshot_key is not None:
                self._last_snapshot_key = None
                _log.info("GSMTC snapshot cleared (no session)")
                self._emit(self._on_snapshot, None)
            return

        session_id = chosen_id
        await self._run_pending(session)
        status = self._status(session, Status)
        title, artist, album, artwork = await self._metadata(session)
        self._title_by_id[session_id] = title
        capabilities = self._capabilities(session)
        snapshot = MediaSnapshot(
            session_id=session_id,
            app_name="Media player",
            status=status,
            track=Track(
                title=title,
                artist=artist,
                album=album,
                artwork=artwork,
                artwork_key=self._track_key,
            ),
            capabilities=capabilities,
            updated_at=time.monotonic(),
        )
        snapshot_key = (
            session_id,
            status.value,
            title,
            artist,
            album,
            capabilities,
            bool(artwork),
        )
        if snapshot_key != self._last_snapshot_key:
            self._last_snapshot_key = snapshot_key
            _log.info(
                "GSMTC snapshot changed: aumid=%s status=%s title=%s artist=%s album=%s artwork=%s",
                session_id,
                status.value,
                bool(title),
                bool(artist),
                bool(album),
                bool(artwork),
            )
            self._emit(self._on_snapshot, snapshot)

    def _choose(self, summaries, selected, current_id):
        by_id = {summary.session_id: summary for summary in summaries}
        if selected and selected in by_id:
            return selected
        if current_id and current_id in by_id:
            return current_id
        for summary in summaries:
            if summary.status is PlaybackStatus.PLAYING:
                return summary.session_id
        if summaries:
            return summaries[0].session_id
        return ""

    async def _run_pending(self, session) -> None:
        with self._lock:
            pending, self._pending = self._pending, []
        for _kind, action in pending:
            try:
                if action == "play_pause":
                    await asyncio.wait_for(
                        session.try_toggle_play_pause_async(), timeout=CALL_TIMEOUT
                    )
                elif action == "previous":
                    await asyncio.wait_for(
                        session.try_skip_previous_async(), timeout=CALL_TIMEOUT
                    )
                elif action == "next":
                    await asyncio.wait_for(
                        session.try_skip_next_async(), timeout=CALL_TIMEOUT
                    )
            except Exception:
                # A refused command is reported by state, never by metadata.
                _log.debug("Media command %s failed", action, exc_info=True)
                continue

    async def _metadata(self, session):
        title = artist = album = ""
        artwork: bytes | None = None
        try:
            props = await asyncio.wait_for(
                session.try_get_media_properties_async(), timeout=CALL_TIMEOUT
            )
        except Exception:
            _log.debug("Media properties fetch failed", exc_info=True)
            props = None
        if props is not None:
            title = clean_text(getattr(props, "title", "") or "", MAX_TITLE)
            artist = clean_text(getattr(props, "artist", "") or "", MAX_ARTIST)
            album = clean_text(
                getattr(props, "album_title", "") or "", MAX_ALBUM
            )
        key = f"{title}|{artist}|{album}"
        if key != self._track_key:
            self._track_key = key
            artwork = await self._read_artwork(props)
            self._artwork[key] = artwork
            self._artwork.move_to_end(key)
            while len(self._artwork) > MAX_ARTWORK_CACHE:
                self._artwork.popitem(last=False)
        else:
            artwork = self._artwork.get(key)
        return title, artist, album, artwork

    async def _read_artwork(self, props) -> bytes | None:
        if props is None:
            return None
        try:
            thumbnail = getattr(props, "thumbnail", None)
            if thumbnail is None:
                return None
            from winrt.windows.storage.streams import Buffer, InputStreamOptions

            stream = await asyncio.wait_for(
                thumbnail.open_read_async(), timeout=ARTWORK_TIMEOUT
            )
            size = int(getattr(stream, "size", 0) or 0)
            if size <= 0 or size > ARTWORK_LIMIT:
                return None
            buffer = Buffer(size)
            await asyncio.wait_for(
                stream.read_async(
                    buffer, buffer.capacity, InputStreamOptions.READ_AHEAD
                ),
                timeout=ARTWORK_TIMEOUT,
            )
            try:
                data = bytes(buffer)
            except Exception:
                data = bytes(memoryview(buffer))
            return data if 0 < len(data) <= ARTWORK_LIMIT else None
        except Exception:
            _log.debug("Media artwork fetch failed", exc_info=True)
            return None

    @staticmethod
    def _status(session, status_enum) -> PlaybackStatus:
        try:
            info = session.get_playback_info()
            value = getattr(info, "playback_status", None)
        except Exception:
            _log.debug("Playback status fetch failed", exc_info=True)
            return PlaybackStatus.UNKNOWN
        if value == status_enum.PLAYING:
            return PlaybackStatus.PLAYING
        if value == status_enum.PAUSED:
            return PlaybackStatus.PAUSED
        stopped = getattr(status_enum, "STOPPED", None)
        closed = getattr(status_enum, "CLOSED", None)
        if value in (stopped, closed):
            return PlaybackStatus.STOPPED
        return PlaybackStatus.UNKNOWN

    @staticmethod
    def _capabilities(session):
        from .base import MediaCapabilities

        try:
            info = session.get_playback_info()
            controls = getattr(info, "controls", None)
        except Exception:
            controls = None
        if controls is None:
            return MediaCapabilities()
        return MediaCapabilities(
            play_pause=bool(
                getattr(controls, "is_play_pause_toggle_enabled", False)
            ),
            next=bool(getattr(controls, "is_next_enabled", False)),
            previous=bool(getattr(controls, "is_previous_enabled", False)),
            stop=bool(getattr(controls, "is_stop_enabled", False)),
        )

    # --- emission --------------------------------------------------------

    def _emit(self, callback, *args) -> None:
        if callback is None or self._stop.is_set():
            return
        try:
            callback(*args)
        except Exception:
            _log.exception("Media backend callback failed")

    def _failure(self, message: str) -> None:
        _log.warning("Media backend failure: %s", message)
        self._emit(self._on_error, message)
