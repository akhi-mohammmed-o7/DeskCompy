"""The single place that owns environment integrations.

The manager keeps app-specific logic out of the buddy window: it starts and
stops the media backend, exposes one immutable snapshot, resolves which
environment may control the buddy, and reports status for the Integration
Manager dialog.  Qt is used only for signals; the integrations themselves are
plain Python.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PyQt6.QtCore import QObject, pyqtSignal

from .base import (
    IntegrationDescriptor,
    IntegrationState,
    MediaBackend,
    MediaSnapshot,
    SessionSummary,
)
from .environments import (
    IMPLEMENTED_ENVIRONMENTS,
    MUSIC,
    is_implemented,
    resolve,
)
from .music import MusicIntegration

_log = logging.getLogger("lumen.integrations.manager")

# A backend factory returns (backend, reason-if-unavailable).
Factory = Callable[[], tuple[MediaBackend | None, str]]


def _default_factory() -> tuple[MediaBackend | None, str]:
    # Imported lazily so this module stays importable on Python 3.10 and on
    # non-Windows machines, where the WinRT packages do not exist.
    from .media_winrt import create_backend

    return create_backend()


class IntegrationManager(QObject):
    """Lifecycle, state and environment arbitration for built-ins."""

    media_changed = pyqtSignal(object)          # MediaSnapshot | None
    sessions_changed = pyqtSignal(object)       # list[SessionSummary]
    environment_changed = pyqtSignal(str)       # "" or an environment key
    integration_changed = pyqtSignal(str)       # integration id

    def __init__(
        self,
        settings,
        *,
        backend_factory: Factory | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._music = MusicIntegration(
            backend_factory or _default_factory,
            enabled=bool(settings.music_enabled),
            auto_detect=bool(settings.music_auto_detect),
            manual_session=str(settings.music_manual_session),
            app_priority=list(settings.app_priority),
        )
        self._music.on_change = self._on_music_change
        self._primary = ""
        self._attention = False
        self._started = False

    # --- properties ------------------------------------------------------

    @property
    def music(self) -> MusicIntegration:
        return self._music

    @property
    def snapshot(self) -> MediaSnapshot | None:
        return self._music.snapshot

    @property
    def sessions(self) -> list[SessionSummary]:
        return self._music.sessions

    @property
    def primary_environment(self) -> str:
        return self._primary

    @property
    def state(self) -> IntegrationState:
        return self._music.state

    @property
    def detail(self) -> str:
        return self._music.detail

    @property
    def descriptors(self) -> list[IntegrationDescriptor]:
        return [self._music.descriptor]

    @property
    def music_available(self) -> bool:
        return self._music.state is not IntegrationState.UNAVAILABLE

    @property
    def music_enabled(self) -> bool:
        return self._music.enabled

    @property
    def manual_environment(self) -> str:
        return str(self._settings.environment_manual or "")

    @property
    def can_activate_music(self) -> bool:
        return bool(self._music.enabled and self.music_available)

    # --- lifecycle -------------------------------------------------------

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        self._sync_running()
        self._evaluate(force=True)

    def stop(self) -> None:
        self._started = False
        self._music.stop()
        self._primary = ""

    def apply_settings(self, settings) -> None:
        self._settings = settings
        self._music.configure(
            auto_detect=bool(settings.music_auto_detect),
            manual_session=str(settings.music_manual_session),
            app_priority=list(settings.app_priority),
        )
        self._music.set_enabled(bool(settings.music_enabled))
        self._sync_running()
        self._evaluate(force=True)

    def set_attention(self, active: bool) -> None:
        """Keep polling while a music panel, widget or manager is open."""
        active = bool(active)
        if active == self._attention:
            return
        self._attention = active
        self._sync_running()
        self._evaluate()

    # --- controls --------------------------------------------------------

    def play_pause(self) -> bool:
        return self._music.command("play_pause")

    def previous(self) -> bool:
        return self._music.command("previous")

    def next(self) -> bool:
        return self._music.command("next")

    def refresh(self) -> None:
        self._music.refresh()
        # A failed worker has already stopped.  An explicit refresh (opening
        # a music surface, or pressing Refresh) is a safe point to retry.
        if (
            self._music.state is IntegrationState.ERROR
            and not self._music.running
            and self._should_run()
        ):
            self._music.start()

    # --- internals -------------------------------------------------------

    def _should_run(self) -> bool:
        if not self._started or not self._music.enabled:
            return False
        if not self._music_available_for_start():
            return False
        manual_music = self.manual_environment == MUSIC
        return bool(
            self._settings.music_auto_detect
            or self._settings.music_manual_session
            or manual_music
            or self._attention
        )

    def _music_available_for_start(self) -> bool:
        # A previous UNAVAILABLE state (missing package, old Python, non-
        # Windows) should not block an explicit retry after the user opens the
        # Integration Manager, but it must not start on its own in the
        # background.
        if self._music.state is IntegrationState.UNAVAILABLE:
            return self._attention
        return True

    def _sync_running(self) -> None:
        should_run = self._should_run()
        if should_run and not self._music.running:
            _log.info("Starting media integration")
            self._music.start()
        elif not should_run and self._music.running:
            _log.info("Stopping media integration")
            self._music.stop()

    def _on_music_change(self) -> None:
        _log.debug("Music change: emitting manager signals")
        self.media_changed.emit(self._music.snapshot)
        self.sessions_changed.emit(self._music.sessions)
        self.integration_changed.emit(self._music.descriptor.id)
        self._evaluate()

    def _evaluate(self, *, force: bool = False) -> None:
        manual = self.manual_environment
        if manual and not self._manual_is_allowed(manual):
            manual = ""
        available = (
            IMPLEMENTED_ENVIRONMENTS if self._music.enabled else ()
        )
        primary = resolve(
            {MUSIC: self._music.active},
            manual,
            self._settings.environment_priority,
            available=available,
        )
        if force or primary != self._primary:
            _log.info(
                "Environment changed: %s -> %s (music_active=%s manual=%s)",
                self._primary or "none",
                primary or "none",
                self._music.active,
                manual or "none",
            )
            self._primary = primary
            self.environment_changed.emit(primary)

    def _manual_is_allowed(self, key: str) -> bool:
        return bool(
            is_implemented(key)
            and key in IMPLEMENTED_ENVIRONMENTS
            and key == MUSIC
            and self.can_activate_music
        )
