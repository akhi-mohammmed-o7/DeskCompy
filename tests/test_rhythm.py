"""Rhythm rules and settings, without opening a window or a global hook."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import glimmer  # noqa: E402
from settings_store import Settings, load_settings  # noqa: E402
import settings_store  # noqa: E402
from states import CALM, SCATTER, SLEEPING, WORKING  # noqa: E402
from tracker import InputTracker, classify  # noqa: E402


class ClassifyTests(unittest.TestCase):
    def test_five_minutes_is_sleep(self) -> None:
        self.assertEqual(classify(0, 0, 300, CALM), SLEEPING)
        self.assertEqual(classify(0, 0, 299, CALM), CALM)

    def test_typing_is_working_and_clicks_are_scatter(self) -> None:
        self.assertEqual(classify(8, 0, 0.2, CALM), WORKING)
        self.assertEqual(classify(0, 4, 0.2, CALM), SCATTER)

    def test_the_busier_hand_wins_when_both_are_busy(self) -> None:
        self.assertEqual(classify(8, 9, 0.2, CALM), SCATTER)
        self.assertEqual(classify(9, 4, 0.2, CALM), WORKING)

    def test_a_short_pause_does_not_drop_glimmer(self) -> None:
        self.assertEqual(classify(0, 0, 5, WORKING), WORKING)
        self.assertEqual(classify(0, 0, 6, WORKING), CALM)

    def test_sleep_wins_over_a_held_state(self) -> None:
        self.assertEqual(classify(0, 0, 300, WORKING), SLEEPING)


class TrackerPrivacyTests(unittest.TestCase):
    def test_printable_keys_are_tracked_without_their_character(self) -> None:
        class KeyA:
            vk = 65
            char = "a"

        class KeyAWithShift:
            vk = 65
            char = "A"

        token = InputTracker._key_token(KeyA())
        self.assertEqual(token, ("vk", 65))
        self.assertEqual(token, InputTracker._key_token(KeyAWithShift()))
        self.assertNotIn("a", repr(token).lower())

    def test_printable_key_without_a_vk_keeps_no_object(self) -> None:
        class Synthetic:
            vk = 0
            char = "z"

        token = InputTracker._key_token(Synthetic())
        self.assertEqual(token, ("printable", 0))
        self.assertNotIn("z", repr(token))

    def test_special_keys_fall_back_to_their_identity(self) -> None:
        marker = object()
        self.assertEqual(InputTracker._key_token(marker), ("key", marker))


class SettingsTests(unittest.TestCase):
    def test_roundtrip_and_rejects_unknown_palette(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "settings.json"
            original = settings_store.settings_file
            settings_store.settings_file = lambda: target
            try:
                Settings(x=12, intention="hold the line", palette="tide", glimmer_seconds=90).save()
                loaded = load_settings()
                self.assertEqual(loaded.x, 12)
                self.assertEqual(loaded.intention, "hold the line")
                self.assertEqual(loaded.palette, "tide")
                self.assertEqual(loaded.glimmer_seconds, 90)

                target.write_text(json.dumps({"palette": "nope", "x": 3}), encoding="utf-8")
                fallback = load_settings()
                self.assertEqual(fallback.palette, "amber")
                self.assertEqual(fallback.x, 3)

                target.write_text("{not json", encoding="utf-8")
                self.assertEqual(load_settings().x, None)
            finally:
                settings_store.settings_file = original

    def test_hostile_numbers_are_clamped_not_crashed(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "settings.json"
            original = settings_store.settings_file
            settings_store.settings_file = lambda: target
            try:
                target.write_text(
                    json.dumps(
                        {
                            "x": 10**100,
                            "y": -(10**100),
                            "next_water_epoch": 1e308,
                            "glimmer_date": "9999-99-99",
                            "glimmer_seconds": 1e308,
                            "history": {"2026-01-01": 1e308},
                            "focus_minutes": 1e308,
                            "focus_sessions": 10**100,
                            "focus_minutes_total": 1e308,
                        }
                    ),
                    encoding="utf-8",
                )
                loaded = load_settings()
                self.assertIsNone(loaded.x)
                self.assertIsNone(loaded.y)
                self.assertIsNone(loaded.next_water_epoch)
                self.assertEqual(loaded.glimmer_date, "")
                self.assertEqual(loaded.glimmer_seconds, 0.0)
                self.assertEqual(loaded.history, {})
                self.assertEqual(loaded.focus_minutes, 25)
                self.assertEqual(loaded.focus_sessions, 0)
                self.assertEqual(loaded.focus_minutes_total, 0.0)
                self.assertEqual(glimmer.week_minutes(loaded), 0)
            finally:
                settings_store.settings_file = original

    def test_non_finite_and_deep_json_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "settings.json"
            original = settings_store.settings_file
            settings_store.settings_file = lambda: target
            try:
                target.write_text('{"x": 7, "glimmer_seconds": Infinity}', encoding="utf-8")
                self.assertEqual(load_settings().x, None)
                target.write_text('{"x": 7, "glimmer_seconds": NaN}', encoding="utf-8")
                self.assertEqual(load_settings().x, None)
                target.write_text("[" * 2000 + "]" * 2000, encoding="utf-8")
                self.assertEqual(load_settings().x, None)
            finally:
                settings_store.settings_file = original

    def test_oversized_settings_file_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "settings.json"
            original = settings_store.settings_file
            settings_store.settings_file = lambda: target
            try:
                target.write_text(" " * (settings_store.MAX_SETTINGS_BYTES + 1), encoding="utf-8")
                self.assertEqual(load_settings().x, None)
            finally:
                settings_store.settings_file = original


if __name__ == "__main__":
    unittest.main()
