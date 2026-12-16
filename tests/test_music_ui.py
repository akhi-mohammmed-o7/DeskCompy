"""Offscreen checks for the music panel, floating widget and manager dialog."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from integrations.manager import IntegrationManager  # noqa: E402
from integrations.manager_ui import IntegrationManagerDialog  # noqa: E402
from integrations.music import make_snapshot  # noqa: E402
from integrations import music_ui  # noqa: E402
from integrations.music_ui import ArtworkCache, MusicPanel, MusicWidget  # noqa: E402
from settings_store import Settings  # noqa: E402

_APP = None


class FakeBackend:
    def start(self, *, on_snapshot, on_sessions, on_error) -> None:
        self.on_snapshot = on_snapshot
        self.on_sessions = on_sessions
        self.on_error = on_error

    def stop(self) -> None:
        pass

    def select_session(self, session_id: str) -> None:
        pass

    def command(self, action: str) -> None:
        pass

    def refresh(self) -> None:
        pass

    def emit(self, snapshot) -> None:
        self.on_snapshot(snapshot)


class MusicUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        global _APP
        _APP = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.settings = Settings()
        self.backend = FakeBackend()
        self.manager = IntegrationManager(
            self.settings, backend_factory=lambda: (self.backend, "")
        )
        self.manager.start()

    def tearDown(self) -> None:
        self.manager.stop()

    def test_panel_reflects_track_and_enables_only_supported_controls(self) -> None:
        panel = MusicPanel(self.manager)
        self.backend.emit(
            make_snapshot(
                session_id="app",
                status="playing",
                title="A quiet song",
                artist="Someone",
                play_pause=True,
                next_track=False,
                previous=True,
            )
        )
        self.assertEqual(panel.title_label.text(), "A quiet song")
        self.assertIn("Someone", panel.artist_label.text())
        self.assertTrue(panel.play_button.isEnabled())
        self.assertTrue(panel.prev_button.isEnabled())
        self.assertFalse(panel.next_button.isEnabled())
        self.assertIn("Playing", panel.status.text())
        self.assertIn("does not allow next", panel.next_button.toolTip())
        panel.close()

    def test_panel_reports_visibility_on_show_and_close(self) -> None:
        seen: list[bool] = []
        panel = MusicPanel(self.manager, on_visibility=seen.append)
        panel.show()
        panel.close()
        self.assertEqual(seen, [True, False])
        self.assertFalse(panel.isVisible())

    def test_panel_disables_everything_without_a_session(self) -> None:
        panel = MusicPanel(self.manager)
        self.assertFalse(panel.play_button.isEnabled())
        self.assertFalse(panel.prev_button.isEnabled())
        self.assertFalse(panel.next_button.isEnabled())
        self.assertEqual(panel.title_label.text(), "Nothing playing")
        panel.close()

    def test_floating_widget_is_independent_and_does_not_quit(self) -> None:
        widget = MusicWidget(self.manager)
        widget.show()
        self.backend.emit(
            make_snapshot(
                session_id="app",
                status="paused",
                title="Mid-song",
                artist="Artist",
                play_pause=True,
            )
        )
        self.assertEqual(widget.title_label.text(), "Mid-song")
        self.assertTrue(widget.isVisible())
        self.assertFalse(
            widget.testAttribute(Qt.WidgetAttribute.WA_QuitOnClose)
        )
        widget.close()
        self.assertFalse(widget.isVisible())

    def test_manager_dialog_lists_only_implemented_environments(self) -> None:
        dialog = IntegrationManagerDialog(self.manager, self.settings)
        labels = [
            dialog.env_list.item(i).text()
            for i in range(dialog.env_list.count())
        ]
        self.assertEqual(labels, ["Music"])
        values = dialog.values()
        self.assertTrue(values["music_enabled"])
        self.assertEqual(values["environment_priority"], ["music"])
        dialog.close()

    def test_artwork_cache_keeps_different_sessions_apart(self) -> None:
        from unittest import mock

        cache = ArtworkCache()
        first = make_snapshot(
            session_id="one", status="playing", artwork=b"first"
        )
        second = make_snapshot(
            session_id="two", status="playing", artwork=b"second"
        )
        self.assertEqual(first.track.artwork_key, second.track.artwork_key)
        calls: list[bytes] = []

        def decode(data, _size):
            calls.append(data)
            return data

        with mock.patch.object(music_ui, "_decode_artwork", side_effect=decode):
            self.assertEqual(cache.pixmap(first, 56), b"first")
            self.assertEqual(cache.pixmap(first, 56), b"first")
            self.assertEqual(cache.pixmap(second, 56), b"second")
        self.assertEqual(calls, [b"first", b"second"])


if __name__ == "__main__":
    unittest.main()
