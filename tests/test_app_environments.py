"""Environment arbitration, music state and integration-manager behaviour.

Everything here is headless.  A fake backend stands in for Windows so the
rules can be tested on any machine and on Python versions that cannot install
PyWinRT.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import settings_store  # noqa: E402
from integrations.base import (  # noqa: E402
    MediaSnapshot,
    PlaybackStatus,
    SessionSummary,
    Track,
)
from integrations.environments import (  # noqa: E402
    DEFAULT_ENVIRONMENT_PRIORITY,
    MUSIC,
    normalise_app_priority,
    normalise_priority,
    resolve,
)
from integrations.manager import IntegrationManager  # noqa: E402
from integrations.music import (  # noqa: E402
    AppProfile,
    MusicIntegration,
    app_name_for,
    make_snapshot,
)
from settings_store import Settings, load_settings  # noqa: E402

class FakeBackend:
    def __init__(self) -> None:
        self.started = False
        self.stopped = False
        self.selected: list[str] = []
        self.commands: list[str] = []
        self.refreshes = 0
        self.on_snapshot = None
        self.on_sessions = None
        self.on_error = None

    def start(self, *, on_snapshot, on_sessions, on_error) -> None:
        self.started = True
        self.on_snapshot = on_snapshot
        self.on_sessions = on_sessions
        self.on_error = on_error

    def stop(self) -> None:
        self.stopped = True

    def select_session(self, session_id: str) -> None:
        self.selected.append(session_id)

    def command(self, action: str) -> None:
        self.commands.append(action)

    def refresh(self) -> None:
        self.refreshes += 1

    def emit_sessions(self, sessions, current="") -> None:
        assert self.on_sessions is not None
        self.on_sessions(sessions, current)

    def emit_snapshot(self, snapshot) -> None:
        assert self.on_snapshot is not None
        self.on_snapshot(snapshot)

    def fail(self, message: str) -> None:
        assert self.on_error is not None
        self.on_error(message)


def _summary(app_id: str, status: PlaybackStatus, title="", current=False):
    return SessionSummary(
        session_id=app_id,
        app_name="Media player",
        status=status,
        title=title,
        is_current=current,
    )


class EnvironmentTests(unittest.TestCase):
    def test_defaults_cover_every_category(self) -> None:
        self.assertEqual(normalise_priority(None), list(DEFAULT_ENVIRONMENT_PRIORITY))
        self.assertIn(MUSIC, DEFAULT_ENVIRONMENT_PRIORITY)
        self.assertEqual(len(DEFAULT_ENVIRONMENT_PRIORITY), 5)

    def test_priority_is_deduplicated_and_unknown_keys_are_dropped(self) -> None:
        self.assertEqual(
            normalise_priority(["gaming", "music", "nope", "gaming"]),
            ["gaming", "music", "study", "development", "entertainment"],
        )

    def test_only_one_environment_wins_by_priority(self) -> None:
        self.assertEqual(
            resolve({"music": True}, "", ["music"]),
            MUSIC,
        )
        self.assertEqual(resolve({"music": False}, "", ["music"]), "")

    def test_manual_wins_but_only_for_implemented_environments(self) -> None:
        self.assertEqual(resolve({"music": False}, MUSIC, ["music"]), MUSIC)
        self.assertEqual(resolve({}, "study", ["music"]), "")
        self.assertEqual(resolve({}, "nonsense", ["music"]), "")

    def test_application_priority_is_bounded_and_cleaned(self) -> None:
        values = [" a ", "a", "", "b", "x" * 300] + [f"app{i}" for i in range(40)]
        clean = normalise_app_priority(values)
        self.assertEqual(clean[:2], ["a", "b"])
        self.assertEqual(len(clean), 32)
        self.assertTrue(all(len(value) <= 200 for value in clean))


class MusicStateTests(unittest.TestCase):
    def test_make_snapshot_caps_text(self) -> None:
        snapshot = make_snapshot(
            session_id="x" * 400,
            status="playing",
            title="t" * 400,
            artist="a" * 400,
            album="b" * 400,
            play_pause=True,
        )
        self.assertLessEqual(len(snapshot.session_id), 200)
        self.assertLessEqual(len(snapshot.track.title), 120)
        self.assertLessEqual(len(snapshot.track.artist), 90)
        self.assertLessEqual(len(snapshot.track.album), 90)
        self.assertTrue(snapshot.capabilities.play_pause)

    def test_missing_metadata_is_harmless(self) -> None:
        snapshot = make_snapshot(session_id="app", status="paused")
        self.assertEqual(snapshot.track.title, "")
        self.assertEqual(snapshot.status, PlaybackStatus.PAUSED)

    def test_profiles_are_exact_and_otherwise_generic(self) -> None:
        profiles = (AppProfile("SpotifyAB.SpotifyMusic_x!Spotify", "Spotify"),)
        self.assertEqual(
            app_name_for("SpotifyAB.SpotifyMusic_x!Spotify", profiles), "Spotify"
        )
        # Without a profile, the exposed identifier is shortened, not invented.
        self.assertEqual(app_name_for("Other.App!Player", profiles), "Player")
        self.assertEqual(app_name_for("Brave", profiles), "Brave")
        self.assertEqual(app_name_for("", profiles), "Media player")

    def test_manual_session_waits_instead_of_switching(self) -> None:
        backend = FakeBackend()

        def factory():
            return backend, ""

        integration = MusicIntegration(
            factory, auto_detect=True, manual_session="Wanted.App!Player"
        )
        integration.start()
        backend.emit_sessions(
            [_summary("Other.App!Player", PlaybackStatus.PLAYING, current=True)],
            "Other.App!Player",
        )
        backend.emit_snapshot(
            make_snapshot(session_id="Other.App!Player", status="playing")
        )
        self.assertIsNone(integration.snapshot)
        self.assertTrue(integration.waiting_for_manual)
        self.assertEqual(integration.selected_session, "")

        backend.emit_sessions(
            [_summary("Wanted.App!Player", PlaybackStatus.PLAYING)],
            "Other.App!Player",
        )
        backend.emit_snapshot(
            make_snapshot(session_id="Wanted.App!Player", status="playing")
        )
        self.assertIsNotNone(integration.snapshot)
        self.assertTrue(integration.active)

    def test_app_priority_beats_the_system_current_session(self) -> None:
        backend = FakeBackend()
        integration = MusicIntegration(
            lambda: (backend, ""), app_priority=["Preferred.App!Player"]
        )
        integration.start()
        backend.emit_sessions(
            [
                _summary("Current.App!Player", PlaybackStatus.PLAYING, current=True),
                _summary("Preferred.App!Player", PlaybackStatus.PLAYING),
            ],
            "Current.App!Player",
        )
        self.assertEqual(integration.selected_session, "Preferred.App!Player")

    def test_capabilities_gate_commands(self) -> None:
        backend = FakeBackend()
        integration = MusicIntegration(lambda: (backend, ""))
        integration.start()
        backend.emit_snapshot(
            make_snapshot(
                session_id="app", status="playing", play_pause=True, next_track=False
            )
        )
        self.assertTrue(integration.command("play_pause"))
        self.assertFalse(integration.command("next"))
        self.assertEqual(backend.commands, ["play_pause"])

    def test_oversized_artwork_is_dropped(self) -> None:
        backend = FakeBackend()
        integration = MusicIntegration(lambda: (backend, ""))
        integration.start()
        backend.emit_snapshot(
            MediaSnapshot(
                session_id="app",
                app_name="Media player",
                status=PlaybackStatus.PLAYING,
                track=Track(title="Song", artwork=b"x" * (5 * 1024 * 1024)),
            )
        )
        self.assertIsNotNone(integration.snapshot)
        self.assertIsNone(integration.snapshot.track.artwork)

    def test_paused_stops_automatic_dancing_but_keeps_environment(self) -> None:
        backend = FakeBackend()
        integration = MusicIntegration(lambda: (backend, ""))
        integration.start()
        backend.emit_snapshot(make_snapshot(session_id="app", status="paused"))
        self.assertTrue(integration.active)
        self.assertEqual(integration.state.value, "paused")

    def test_an_error_is_reported_without_metadata(self) -> None:
        backend = FakeBackend()
        integration = MusicIntegration(lambda: (backend, ""))
        integration.start()
        backend.emit_snapshot(make_snapshot(session_id="app", status="playing"))
        backend.fail("Session lost.")
        self.assertIsNone(integration.snapshot)
        self.assertEqual(integration.state.value, "error")
        self.assertEqual(integration.detail, "Session lost.")

    def test_disabling_stops_the_backend_and_clears_state(self) -> None:
        backend = FakeBackend()
        integration = MusicIntegration(lambda: (backend, ""))
        integration.start()
        backend.emit_snapshot(make_snapshot(session_id="app", status="playing"))
        integration.set_enabled(False)
        self.assertTrue(backend.stopped)
        self.assertIsNone(integration.snapshot)
        self.assertEqual(integration.state.value, "disabled")


class ManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.backend = FakeBackend()
        self.settings = Settings()
        self.manager = IntegrationManager(
            self.settings, backend_factory=lambda: (self.backend, "")
        )
        self.environments: list[str] = []
        self.manager.environment_changed.connect(self.environments.append)

    def tearDown(self) -> None:
        self.manager.stop()

    def test_playing_activates_music_environment(self) -> None:
        self.manager.start()
        self.assertTrue(self.backend.started)
        self.backend.emit_snapshot(make_snapshot(session_id="app", status="playing"))
        self.assertEqual(self.manager.primary_environment, MUSIC)

    def test_manual_environment_beats_automatic(self) -> None:
        self.manager.start()
        self.backend.emit_snapshot(make_snapshot(session_id="app", status="playing"))
        self.settings.environment_manual = MUSIC
        self.manager.apply_settings(self.settings)
        self.backend.emit_snapshot(make_snapshot(session_id="app", status="paused"))
        self.assertEqual(self.manager.primary_environment, MUSIC)

    def test_pausing_keeps_music_but_stopping_returns_to_default(self) -> None:
        self.manager.start()
        self.backend.emit_snapshot(make_snapshot(session_id="app", status="paused"))
        self.assertEqual(self.manager.primary_environment, MUSIC)
        self.backend.emit_snapshot(make_snapshot(session_id="app", status="stopped"))
        self.assertEqual(self.manager.primary_environment, "")

    def test_automatic_detection_off_does_not_poll(self) -> None:
        self.manager.start()
        self.settings.music_auto_detect = False
        self.manager.apply_settings(self.settings)
        self.assertFalse(self.manager.music.running)
        self.manager.set_attention(True)
        self.assertTrue(self.manager.music.running)

    def test_manual_connection_works_with_automatic_detection_off(self) -> None:
        self.manager.start()
        self.settings.music_auto_detect = False
        self.settings.music_manual_session = "Chosen.App!Player"
        self.manager.apply_settings(self.settings)
        self.assertTrue(self.backend.started)
        self.backend.emit_sessions(
            [_summary("Chosen.App!Player", PlaybackStatus.PLAYING)],
            "",
        )
        self.backend.emit_snapshot(
            make_snapshot(session_id="Chosen.App!Player", status="playing")
        )
        self.assertEqual(self.manager.primary_environment, MUSIC)

    def test_disable_is_idempotent_and_clears_environment(self) -> None:
        self.manager.start()
        self.backend.emit_snapshot(make_snapshot(session_id="app", status="playing"))
        self.settings.music_enabled = False
        self.manager.apply_settings(self.settings)
        self.manager.apply_settings(self.settings)
        self.assertFalse(self.manager.music_enabled)
        self.assertEqual(self.manager.primary_environment, "")
        self.assertTrue(self.backend.stopped)

    def test_controls_forward_only_supported_actions(self) -> None:
        self.manager.start()
        self.backend.emit_snapshot(
            make_snapshot(
                session_id="app",
                status="playing",
                play_pause=True,
                next_track=True,
                previous=False,
            )
        )
        self.assertTrue(self.manager.play_pause())
        self.assertTrue(self.manager.next())
        self.assertFalse(self.manager.previous())
        self.assertEqual(self.backend.commands, ["play_pause", "next"])

    def test_a_failed_worker_can_be_retried_explicitly(self) -> None:
        self.manager.start()
        self.backend.emit_snapshot(make_snapshot(session_id="app", status="playing"))
        self.backend.fail("Session lost.")
        self.assertEqual(self.manager.state.value, "error")
        self.assertFalse(self.manager.music.running)
        self.manager.refresh()
        self.assertTrue(self.manager.music.running)

    def test_unavailable_backend_does_not_break_the_manager(self) -> None:
        manager = IntegrationManager(
            self.settings, backend_factory=lambda: (None, "Not here.")
        )
        manager.start()
        self.assertEqual(manager.state.value, "unavailable")
        self.assertEqual(manager.detail, "Not here.")
        self.assertFalse(manager.play_pause())
        manager.stop()


class SettingsMigrationTests(unittest.TestCase):
    def test_new_defaults_are_present(self) -> None:
        settings = Settings()
        self.assertTrue(settings.music_enabled)
        self.assertTrue(settings.music_auto_detect)
        self.assertEqual(settings.music_dance, "auto")
        self.assertTrue(settings.environment_reactions)
        self.assertEqual(
            settings.environment_priority, list(DEFAULT_ENVIRONMENT_PRIORITY)
        )

    def test_roundtrip_and_salvage(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "settings.json"
            original = settings_store.settings_file
            settings_store.settings_file = lambda: target
            try:
                Settings(
                    music_enabled=False,
                    music_dance="off",
                    music_manual_session="Player.App!Music",
                    environment_manual=MUSIC,
                    environment_priority=["gaming", "music", "nope"],
                    app_priority=["A.App!One", "A.App!One", "B.App!Two"],
                    music_widget_x=120,
                    music_widget_y=240,
                    environment_reactions=False,
                ).save()
                loaded = load_settings()
                self.assertFalse(loaded.music_enabled)
                self.assertEqual(loaded.music_dance, "off")
                self.assertEqual(loaded.music_manual_session, "Player.App!Music")
                self.assertEqual(loaded.environment_manual, MUSIC)
                self.assertEqual(loaded.environment_priority[0], "gaming")
                self.assertEqual(
                    loaded.app_priority, ["A.App!One", "B.App!Two"]
                )
                self.assertEqual(loaded.music_widget_x, 120)
                self.assertFalse(loaded.environment_reactions)

                target.write_text(
                    json.dumps(
                        {
                            "music_dance": "wild",
                            "environment_manual": "study",
                            "environment_priority": "nope",
                            "app_priority": {"bad": True},
                            "music_widget_x": "far",
                        }
                    ),
                    encoding="utf-8",
                )
                salvaged = load_settings()
                self.assertEqual(salvaged.music_dance, "auto")
                self.assertEqual(salvaged.environment_manual, "")
                self.assertEqual(
                    salvaged.environment_priority,
                    list(DEFAULT_ENVIRONMENT_PRIORITY),
                )
                self.assertEqual(salvaged.app_priority, [])
                self.assertIsNone(salvaged.music_widget_x)
            finally:
                settings_store.settings_file = original


if __name__ == "__main__":
    unittest.main()
