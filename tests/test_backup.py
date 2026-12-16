"""Backup & Restore: export, preview, restore, safety and auto-backup rules."""

from __future__ import annotations

import base64
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import backup  # noqa: E402
import settings_store  # noqa: E402
from custom import load_custom_buddies  # noqa: E402
from rewards import ACCESSORIES  # noqa: E402
from settings_store import Settings, load_settings  # noqa: E402


class BackupTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.settings_path = self.tmp / "settings.json"
        self.buddies = self.tmp / "buddies"
        self.buddies.mkdir()
        self._original_settings_file = settings_store.settings_file
        settings_store.settings_file = lambda: self.settings_path

    def tearDown(self) -> None:
        settings_store.settings_file = self._original_settings_file
        self._tmp.cleanup()

    def make_buddy(self, root: Path, slug: str, manifest: dict, art: dict[str, bytes] | None = None) -> Path:
        folder = root / slug
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "buddy.json").write_text(json.dumps(manifest), encoding="utf-8")
        for name, data in (art or {}).items():
            (folder / name).write_bytes(data)
        return folder

    def write_backup(self, document: dict, name: str = "test.deskcompy-backup") -> Path:
        target = self.tmp / name
        target.write_text(json.dumps(document), encoding="utf-8")
        return target


class ExportTests(BackupTestBase):
    def test_empty_data_roundtrips(self) -> None:
        settings = Settings()
        target = backup.export_backup(self.tmp / "empty.deskcompy-backup", settings)
        parsed = backup.read_backup(target)
        self.assertEqual(parsed["app_version"], backup.VERSION)
        summary = backup.describe_backup(parsed)
        self.assertEqual(summary["focus_sessions"], 0)
        self.assertEqual(summary["focus_log_entries"], 0)
        self.assertEqual(summary["custom_buddies"], 0)
        self.assertEqual(summary["custom_buddy_files"], 0)
        self.assertEqual(summary["wardrobe_total"], len(ACCESSORIES))

    def test_export_refuses_to_overwrite_an_existing_file(self) -> None:
        target = self.tmp / "keep.deskcompy-backup"
        target.write_text("hand-made", encoding="utf-8")
        with self.assertRaises(backup.BackupError):
            backup.export_backup(target, Settings())
        self.assertEqual(target.read_text(encoding="utf-8"), "hand-made")
        backup.export_backup(target, Settings(), overwrite=True)
        self.assertEqual(backup.read_backup(target)["app_version"], backup.VERSION)

    def test_wardrobe_progress_and_preferences_are_preserved(self) -> None:
        settings = Settings(
            nickname="Mochi",
            character="cat",
            intention="finish the chapter",
            palette="moss",
            coat="rose",
            activity_pin="study",
            focus_sessions=7,
            focus_minutes_total=185.0,
            focus_log=[
                "2026-12-13T09:00|25",
                "2026-12-14T10:00|25",
                "2026-12-15T11:00|25",
            ],
            glimmer_date="2026-12-15",
            glimmer_seconds=1234.0,
            history={"2026-12-14": 900.0, "2026-12-15": 300.0},
            accessory="scarf",
            music_enabled=False,
            music_dance="off",
            perf_metrics=["cpu", "ram"],
            auto_backup=True,
            backup_keep=7,
            dim_focus=False,
            chatter="quiet",
        )
        target = backup.export_backup(
            self.tmp / "rich.deskcompy-backup", settings, buddy_folders=[]
        )
        parsed = backup.read_backup(target)
        summary = backup.describe_backup(parsed)
        self.assertEqual(summary["focus_sessions"], 7)
        self.assertEqual(summary["focus_log_entries"], 3)
        self.assertEqual(summary["current_streak"], 3)
        self.assertEqual(summary["equipped"], "Long scarf")
        self.assertGreaterEqual(summary["wardrobe_unlocked"], 1)
        preview = backup.preview_text(summary)
        self.assertIn("DeskCompy", preview)
        self.assertIn("Mochi", preview)

        # Restore onto a clean installation (fresh settings + empty buddies dir).
        clean_settings = self.tmp / "clean" / "settings.json"
        clean_buddies = self.tmp / "clean" / "buddies"
        report = backup.restore_backup(
            parsed,
            settings_target=clean_settings,
            buddies_target=clean_buddies,
            make_safety_backup=False,
        )
        self.assertTrue(report["settings_saved"])
        restored = load_settings(clean_settings)
        self.assertEqual(restored.nickname, "Mochi")
        self.assertEqual(restored.character, "cat")
        self.assertEqual(restored.intention, "finish the chapter")
        self.assertEqual(restored.palette, "moss")
        self.assertEqual(restored.coat, "rose")
        self.assertEqual(restored.activity_pin, "study")
        self.assertEqual(restored.focus_sessions, 7)
        self.assertEqual(restored.focus_minutes_total, 185.0)
        self.assertEqual(restored.focus_log, settings.focus_log)
        self.assertEqual(restored.accessory, "scarf")
        self.assertEqual(restored.history, settings.history)
        self.assertEqual(restored.perf_metrics, ["cpu", "ram"])
        self.assertTrue(restored.auto_backup)
        self.assertEqual(restored.backup_keep, 7)
        self.assertFalse(restored.music_enabled)
        self.assertEqual(restored.music_dance, "off")
        self.assertEqual(restored.glimmer_seconds, 1234.0)

    def test_unearned_accessory_is_dropped(self) -> None:
        document = backup.build_backup(Settings(focus_sessions=0, accessory="medal"))
        parsed = {
            "app_version": backup.VERSION,
            "created": "2026-12-15T00:00:00+00:00",
            "settings": document["settings"],
            "custom_buddies": {},
        }
        target = self.tmp / "cheat" / "settings.json"
        backup.restore_backup(
            parsed, settings_target=target, buddies_target=self.tmp / "b", make_safety_backup=False
        )
        self.assertNotEqual(load_settings(target).accessory, "medal")

    def test_custom_buddies_and_art_roundtrip(self) -> None:
        source = self.tmp / "source_buddies"
        png = b"\x89PNG\r\n\x1a\n" + b"fake image body"
        webp = b"RIFF....WEBP" + b"more"
        self.make_buddy(
            source,
            "bean",
            {"name": "Bean", "species": "desk bean", "shape": "frog"},
            {"calm.png": png, "working_0.webp": webp, "notes.txt": b"skip me"},
        )
        self.make_buddy(source, "toast", {"name": "Toast", "shape": "cat"})
        (source / "README.txt").write_text("not a buddy", encoding="utf-8")
        target = backup.export_backup(
            self.tmp / "buddies.deskcompy-backup", Settings(), buddy_folders=[source]
        )
        parsed = backup.read_backup(target)
        self.assertEqual(set(parsed["custom_buddies"]), {"bean", "toast"})
        self.assertEqual(
            set(parsed["custom_buddies"]["bean"]["files"]), {"calm.png", "working_0.webp"}
        )
        self.assertEqual(parsed["custom_buddies"]["bean"]["files"]["calm.png"], png)

        clean_buddies = self.tmp / "restored_buddies"
        backup.restore_backup(
            parsed,
            settings_target=self.tmp / "clean.json",
            buddies_target=clean_buddies,
            make_safety_backup=False,
        )
        self.assertEqual((clean_buddies / "bean" / "calm.png").read_bytes(), png)
        self.assertEqual(
            (clean_buddies / "bean" / "working_0.webp").read_bytes(), webp
        )
        self.assertFalse((clean_buddies / "bean" / "notes.txt").exists())
        self.assertFalse((clean_buddies / "README.txt").exists())
        loaded = load_custom_buddies([clean_buddies])
        self.assertEqual(set(loaded), {"bean", "toast"})
        self.assertEqual(loaded["bean"].name, "Bean")

    def test_path_like_buddy_names_and_builtin_names_are_not_exported(self) -> None:
        source = self.tmp / "odd_buddies"
        self.make_buddy(source, "cat", {"name": "Fake cat"})  # built-in id
        (source / "Bad Name").mkdir()
        (source / "Bad Name" / "buddy.json").write_text("{}", encoding="utf-8")
        collected = backup.collect_custom_buddies([source])
        self.assertEqual(collected, {})


class RestoreSafetyTests(BackupTestBase):
    def _valid_document(self, nickname: str = "Restored") -> dict:
        settings = Settings(nickname=nickname, focus_sessions=3, focus_log=["2026-12-15T10:00|25"])
        document = backup.build_backup(settings, buddy_folders=[])
        return document

    def test_restore_over_existing_data_makes_a_safety_backup_and_keeps_unrelated_buddies(self) -> None:
        Settings(nickname="Before", focus_sessions=9).save()
        self.make_buddy(
            self.buddies,
            "bean",
            {"name": "Old Bean", "shape": "frog"},
            {"calm.png": b"old"},
        )
        self.make_buddy(self.buddies, "keepme", {"name": "Keep Me"})

        document = self._valid_document("After")
        new_png = b"new art"
        self.make_buddy(self.tmp / "src", "bean", {"name": "New Bean", "shape": "frog"}, {"calm.png": new_png})
        document["custom_buddies"] = backup._encode_buddies(
            backup.collect_custom_buddies([self.tmp / "src"])
        )
        parsed = backup.read_backup(self.write_backup(document))
        report = backup.restore_backup(parsed, buddies_target=self.buddies)

        self.assertEqual(load_settings(self.settings_path).nickname, "After")
        self.assertEqual(load_settings(self.settings_path).focus_sessions, 3)
        self.assertTrue(Path(report["safety_backup"]).is_file())
        safety = backup.read_backup(Path(report["safety_backup"]))
        self.assertEqual(safety["settings"]["nickname"], "Before")
        self.assertEqual(safety["settings"]["focus_sessions"], 9)
        self.assertIn("bean", safety["custom_buddies"])

        self.assertEqual(
            json.loads((self.buddies / "bean" / "buddy.json").read_text(encoding="utf-8"))["name"],
            "New Bean",
        )
        self.assertEqual((self.buddies / "bean" / "calm.png").read_bytes(), new_png)
        self.assertTrue((self.buddies / "keepme" / "buddy.json").is_file())

    def test_machine_local_fields_are_not_overwritten(self) -> None:
        Settings(x=111, y=222, music_widget_x=333, music_widget_y=444, launch_at_start=False, backup_dir="D:/mine").save()
        document = self._valid_document()
        document["settings"].update(
            {"x": 900, "y": 800, "music_widget_x": 700, "music_widget_y": 600, "launch_at_start": True, "backup_dir": "C:/bad", "last_backup": 123.0}
        )
        parsed = backup.read_backup(self.write_backup(document))
        backup.restore_backup(parsed, buddies_target=self.buddies, make_safety_backup=False)
        restored = load_settings(self.settings_path)
        self.assertEqual((restored.x, restored.y), (111, 222))
        self.assertEqual((restored.music_widget_x, restored.music_widget_y), (333, 444))
        self.assertFalse(restored.launch_at_start)
        self.assertEqual(restored.backup_dir, "D:/mine")
        self.assertIsNone(restored.last_backup)

    def test_invalid_files_leave_existing_data_untouched(self) -> None:
        Settings(nickname="Current").save()
        before = self.settings_path.read_text(encoding="utf-8")
        bad_payloads = [
            b"not json",
            b"[]",
            b'{"format": "something-else", "format_version": 1}',
            json.dumps({"format": backup.BACKUP_FORMAT, "format_version": 99, "created": "x", "app_version": "9", "settings": {}}).encode(),
            json.dumps({"format": backup.BACKUP_FORMAT, "format_version": 1, "created": "x", "app_version": "1.6.2", "settings": []}).encode(),
            json.dumps({"format": backup.BACKUP_FORMAT, "format_version": 1, "created": "x", "app_version": "1.6.2", "settings": {}, "custom_buddies": []}).encode(),
            json.dumps({"format": backup.BACKUP_FORMAT, "format_version": 1, "created": "x", "app_version": "1.6.2", "settings": {}, "custom_buddies": {"../evil": {"manifest": "{}"}}}).encode(),
            json.dumps({"format": backup.BACKUP_FORMAT, "format_version": 1, "created": "x", "app_version": "1.6.2", "settings": {}, "custom_buddies": {"bean": {"manifest": "not json"}}}).encode(),
            json.dumps({"format": backup.BACKUP_FORMAT, "format_version": 1, "created": "x", "app_version": "1.6.2", "settings": {}, "custom_buddies": {"bean": {"manifest": "{}", "files": {"../x.png": "aGk="}}}}).encode(),
            json.dumps({"format": backup.BACKUP_FORMAT, "format_version": 1, "created": "x", "app_version": "1.6.2", "settings": {}, "custom_buddies": {"bean": {"manifest": "{}", "files": {"x.png": "!!!not-base64!!!"}}}}).encode(),
            json.dumps({"format": backup.BACKUP_FORMAT, "format_version": 1, "created": "x", "app_version": "1.6.2", "settings": {}, "custom_buddies": {"cat": {"manifest": "{}"}}}).encode(),
        ]
        for index, payload in enumerate(bad_payloads):
            path = self.tmp / f"bad{index}.deskcompy-backup"
            path.write_bytes(payload)
            with self.assertRaises(backup.BackupError, msg=str(index)):
                backup.read_backup(path)
        self.assertEqual(self.settings_path.read_text(encoding="utf-8"), before)
        self.assertEqual(list(self.buddies.iterdir()), [])

    def test_non_finite_json_and_oversized_files_are_rejected(self) -> None:
        path = self.tmp / "nan.deskcompy-backup"
        path.write_text('{"format": "deskcompy-backup", "format_version": 1, "created": "x", "app_version": "1.6.2", "settings": {"glimmer_seconds": NaN}}', encoding="utf-8")
        with self.assertRaises(backup.BackupError):
            backup.read_backup(path)
        with mock.patch.object(backup, "MAX_BACKUP_BYTES", 64):
            with self.assertRaises(backup.BackupError):
                backup.read_backup(path)

    def test_too_many_art_files_or_oversized_manifest_are_rejected(self) -> None:
        document = self._valid_document()
        document["custom_buddies"] = {
            "bean": {
                "manifest": "{}",
                "files": {
                    "calm.png": base64.b64encode(b"x").decode("ascii"),
                    "working.png": base64.b64encode(b"y").decode("ascii"),
                },
            }
        }
        parsed = backup.read_backup(self.write_backup(document))
        with mock.patch.object(backup, "MAX_BUDDY_FILES", 1):
            with self.assertRaises(backup.BackupError):
                backup.read_backup(self.tmp / "test.deskcompy-backup")
        self.assertIn("bean", parsed["custom_buddies"])
        document["custom_buddies"]["bean"]["manifest"] = "x" * 200
        with mock.patch.object(backup, "MAX_BUDDY_MANIFEST_BYTES", 32):
            with self.assertRaises(backup.BackupError):
                backup.read_backup(self.write_backup(document, "bigmanifest.deskcompy-backup"))

    def test_failed_restore_rolls_back_previous_data(self) -> None:
        Settings(nickname="Before", focus_sessions=2).save()
        document = self._valid_document("After")
        document["custom_buddies"] = {
            "bean": {
                "manifest": json.dumps({"name": "Bean", "shape": "frog"}),
                "files": {"calm.png": base64.b64encode(b"png").decode("ascii")},
            }
        }
        parsed = backup.read_backup(self.write_backup(document))
        real_write = backup._atomic_write

        def failing_write(path: Path, payload: bytes) -> None:
            if Path(path).name == "calm.png":
                raise backup.BackupError("Simulated disk error.")
            real_write(path, payload)

        with mock.patch.object(backup, "_atomic_write", side_effect=failing_write):
            with self.assertRaises(backup.BackupError) as caught:
                backup.restore_backup(parsed, buddies_target=self.buddies, make_safety_backup=False)
        self.assertIn("previous data was kept", str(caught.exception).lower())
        restored = load_settings(self.settings_path)
        self.assertEqual(restored.nickname, "Before")
        self.assertEqual(restored.focus_sessions, 2)
        self.assertFalse((self.buddies / "bean" / "calm.png").exists())

    def test_restore_stops_when_a_buddy_folder_is_a_link(self) -> None:
        document = self._valid_document("After")
        document["custom_buddies"] = {
            "bean": {"manifest": "{}", "files": {}},
        }
        parsed = backup.read_backup(self.write_backup(document))
        with mock.patch.object(backup, "_is_link", side_effect=lambda path: Path(path).name == "bean"):
            with self.assertRaises(backup.BackupError):
                backup.restore_backup(parsed, buddies_target=self.buddies, make_safety_backup=True)
        self.assertFalse((self.buddies / "bean").exists())

    def test_restore_stops_when_the_buddies_root_is_a_link(self) -> None:
        parsed = backup.read_backup(
            self.write_backup(self._valid_document("After"))
        )
        with mock.patch.object(
            backup, "_is_link", side_effect=lambda path: Path(path) == self.buddies
        ):
            with self.assertRaises(backup.BackupError):
                backup.restore_backup(
                    parsed, buddies_target=self.buddies, make_safety_backup=True
                )
        self.assertFalse(self.settings_path.exists())
        self.assertFalse((self.tmp / "backups").exists())

    def test_replacing_a_custom_buddy_removes_stale_art(self) -> None:
        self.make_buddy(
            self.buddies,
            "bean",
            {"name": "Old Bean", "shape": "frog"},
            {"calm.png": b"old calm", "working.png": b"old working", "notes.txt": b"mine"},
        )
        document = self._valid_document("After")
        document["custom_buddies"] = {
            "bean": {
                "manifest": json.dumps({"name": "New Bean", "shape": "frog"}),
                "files": {"calm.png": base64.b64encode(b"new calm").decode("ascii")},
            }
        }
        parsed = backup.read_backup(self.write_backup(document))
        backup.restore_backup(parsed, buddies_target=self.buddies, make_safety_backup=False)
        self.assertEqual((self.buddies / "bean" / "calm.png").read_bytes(), b"new calm")
        self.assertFalse((self.buddies / "bean" / "working.png").exists())
        self.assertTrue((self.buddies / "bean" / "notes.txt").is_file())


class AutomaticBackupTests(BackupTestBase):
    def test_due_rules_and_retention(self) -> None:
        directory = self.tmp / "auto"
        settings = Settings(auto_backup=False, backup_dir=str(directory), backup_keep=3)
        self.assertFalse(backup.auto_backup_due(settings, now=1_000_000))
        settings.auto_backup = True
        self.assertTrue(backup.auto_backup_due(settings, now=1_000_000))

        base = datetime(2026, 12, 15, 9, 0).timestamp()
        written: list[Path] = []
        for index in range(5):
            moment = base + index * (backup.AUTO_BACKUP_INTERVAL_SECONDS + 60)
            path = backup.run_auto_backup(settings, now=moment, buddy_folders=[])
            self.assertIsNotNone(path)
            written.append(path)
            self.assertEqual(settings.last_backup, moment)
            self.assertFalse(backup.auto_backup_due(settings, now=moment + 60))
            self.assertTrue(
                backup.auto_backup_due(
                    settings, now=moment + backup.AUTO_BACKUP_INTERVAL_SECONDS + 1
                )
            )
        remaining = sorted(
            item.name for item in directory.glob("deskcompy-auto-*")
        )
        self.assertEqual(len(remaining), 3)
        self.assertEqual(remaining, sorted(item.name for item in written[-3:]))
        # The saved settings file records the last backup time.
        self.assertEqual(load_settings().last_backup, settings.last_backup)

    def test_unrelated_files_are_not_pruned(self) -> None:
        directory = self.tmp / "auto"
        directory.mkdir()
        (directory / "my-own-copy.deskcompy-backup").write_text("mine", encoding="utf-8")
        for index in range(4):
            (directory / f"deskcompy-auto-2026121{index}-090000.deskcompy-backup").write_text("x", encoding="utf-8")
        backup.prune_backups(directory, 2)
        self.assertTrue((directory / "my-own-copy.deskcompy-backup").is_file())
        self.assertEqual(len(list(directory.glob("deskcompy-auto-*"))), 2)

    def test_missing_or_unwritable_location_fails_gracefully(self) -> None:
        blocker = self.tmp / "not-a-folder"
        blocker.write_text("file", encoding="utf-8")
        settings = Settings(auto_backup=True, backup_dir=str(blocker / "sub"))
        self.assertIsNone(backup.run_auto_backup(settings, buddy_folders=[]))
        self.assertIsNone(settings.last_backup)
        with mock.patch.object(backup, "export_backup", side_effect=backup.BackupError("denied")):
            self.assertIsNone(backup.run_auto_backup(Settings(auto_backup=True, backup_dir=str(self.tmp / "x")), buddy_folders=[]))
        # Automatic backup off never runs.
        self.assertFalse(backup.auto_backup_due(Settings(auto_backup=False)))

    def test_default_backup_directory_is_under_user_config(self) -> None:
        with mock.patch.object(backup.paths, "config_dir", return_value=self.tmp / "cfg"):
            directory = backup.backup_directory(Settings())
        self.assertEqual(directory, self.tmp / "cfg" / "backups")
        custom = Settings(backup_dir=str(self.tmp / "chosen"))
        self.assertEqual(backup.backup_directory(custom), self.tmp / "chosen")


if __name__ == "__main__":
    unittest.main()
