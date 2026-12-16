"""Feedback destinations, privacy rules, issue forms and the dialog."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import feedback  # noqa: E402
from paths import VERSION  # noqa: E402

_APP = None


class FeedbackDestinationTests(unittest.TestCase):
    def test_public_categories_point_at_structured_issue_forms(self) -> None:
        urls = {
            key: feedback.issue_url(key) for key in ("bug", "feature", "general")
        }
        for key, url in urls.items():
            self.assertTrue(url.startswith(feedback.REPO_URL + "/issues/new?template="))
            self.assertIn(feedback.BY_KEY[key].template, url)
            template = ROOT / ".github" / "ISSUE_TEMPLATE" / feedback.BY_KEY[key].template
            self.assertTrue(template.is_file(), template)
        self.assertEqual(feedback.issue_url("private"), "")
        self.assertEqual(feedback.issue_url("nope"), "")

    def test_issue_forms_have_valid_basic_structure(self) -> None:
        required_ids = {
            "bug_report.yml": {"summary", "app_version", "windows_version", "feature", "expected", "actual", "steps", "reproducible"},
            "feature_request.yml": {"title", "problem", "solution"},
            "general_feedback.yml": {"category", "description"},
        }
        for filename, ids in required_ids.items():
            path = ROOT / ".github" / "ISSUE_TEMPLATE" / filename
            text = path.read_text(encoding="utf-8")
            self.assertIn("name:", text)
            self.assertIn("description:", text)
            self.assertIn("body:", text)
            self.assertIn("type: markdown", text)
            self.assertIn("type: textarea", text)
            self.assertIn("validations:", text)
            for expected in ids:
                self.assertIn(f"id: {expected}", text, filename)
            # YAML requires two-space body indentation for list entries.
            self.assertTrue(any(line.startswith("  - type:") for line in text.splitlines()))
            # No tabs in YAML.
            self.assertNotIn("\t", text)

    def test_config_disables_blank_issues_and_links_website(self) -> None:
        text = (ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("blank_issues_enabled: false", text)
        self.assertIn(feedback.DISCUSSIONS_URL, text)

    def test_private_feedback_is_inactive_without_a_verified_address(self) -> None:
        with mock.patch.object(feedback, "PRIVATE_FEEDBACK_EMAIL", ""):
            self.assertFalse(feedback.private_feedback_available())
            self.assertIsNone(feedback.private_feedback_url())

    def test_private_feedback_uses_configured_address_only(self) -> None:
        with mock.patch.object(feedback, "PRIVATE_FEEDBACK_EMAIL", "owner@example.org"):
            self.assertTrue(feedback.private_feedback_available())
            url = feedback.private_feedback_url("DeskCompy feedback")
            self.assertIsNotNone(url)
            self.assertTrue(url.startswith("mailto:owner@example.org?subject="))
            # No diagnostics or body are prefilled.
            self.assertNotIn("body=", url)
            self.assertNotIn(VERSION, url)
        for bad in ("not-an-address", "two words@example.org", ""):
            with mock.patch.object(feedback, "PRIVATE_FEEDBACK_EMAIL", bad):
                self.assertIsNone(feedback.private_feedback_url())

    def test_privacy_note_states_nothing_is_attached(self) -> None:
        note = feedback.PRIVACY_NOTE.lower()
        self.assertIn("nothing is attached", note)
        self.assertIn("does not send", note)

    def test_app_info_has_no_personal_data(self) -> None:
        text = feedback.app_info_text(VERSION)
        self.assertIn(f"DeskCompy {VERSION}", text)
        self.assertIn("OS:", text)
        home = str(Path.home())
        if home:
            self.assertNotIn(home, text)
        username = os.environ.get("USERNAME") or os.environ.get("USER") or ""
        if len(username) >= 3:
            self.assertNotIn(username, text)
        self.assertNotIn("settings", text.lower())

    def test_discussions_flag_is_honest(self) -> None:
        # Not enabled by this work; the dialog explains the limitation.
        self.assertFalse(feedback.DISCUSSIONS_ENABLED)
        self.assertEqual(feedback.discussions_url(), feedback.REPO_URL + "/discussions")


class FeedbackDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        global _APP
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtWidgets import QApplication

        _APP = QApplication.instance() or QApplication([])

    def test_dialog_lists_categories_and_disables_unconfigured_private(self) -> None:
        from ui_engine import FeedbackDialog

        with mock.patch.object(feedback, "PRIVATE_FEEDBACK_EMAIL", ""):
            dialog = FeedbackDialog()
            self.assertTrue(dialog.buttons["bug"].isEnabled())
            self.assertTrue(dialog.buttons["feature"].isEnabled())
            self.assertTrue(dialog.buttons["general"].isEnabled())
            self.assertFalse(dialog.buttons["private"].isEnabled())
            self.assertIn("not set up", dialog.buttons["private"].text())
            self.assertTrue(dialog.discussions_button.isEnabled())
            dialog.close()

    def test_private_button_enables_when_owner_sets_an_address(self) -> None:
        from ui_engine import FeedbackDialog

        with mock.patch.object(feedback, "PRIVATE_FEEDBACK_EMAIL", "owner@example.org"):
            dialog = FeedbackDialog()
            self.assertTrue(dialog.buttons["private"].isEnabled())
            with mock.patch(
                "PyQt6.QtGui.QDesktopServices.openUrl", return_value=True
            ) as opened:
                dialog._open_private()
            self.assertEqual(opened.call_count, 1)
            url = opened.call_args.args[0].toString()
            self.assertTrue(url.startswith("mailto:owner@example.org"))
            dialog.close()

    def test_public_button_opens_the_github_issue_form(self) -> None:
        from PyQt6.QtGui import QDesktopServices
        from ui_engine import FeedbackDialog

        dialog = FeedbackDialog()
        for key in ("bug", "feature", "general"):
            with mock.patch.object(
                QDesktopServices, "openUrl", return_value=True
            ) as opened:
                dialog.buttons[key].click()
            self.assertEqual(opened.call_count, 1)
            url = opened.call_args.args[0].toString()
            self.assertIn(feedback.BY_KEY[key].template, url)
        with mock.patch.object(QDesktopServices, "openUrl", return_value=False):
            dialog.buttons["bug"].click()
        self.assertIn("Could not open", dialog.status.text())
        dialog.close()

    def test_copy_app_info_copies_only_version_and_os(self) -> None:
        from PyQt6.QtWidgets import QApplication
        from ui_engine import FeedbackDialog

        dialog = FeedbackDialog()
        dialog._copy_app_info()
        clipboard = QApplication.clipboard()
        self.assertIsNotNone(clipboard)
        copied = clipboard.text()
        self.assertIn(VERSION, copied)
        self.assertIn("OS:", copied)
        self.assertNotIn(str(Path.home()), copied)
        dialog.close()


if __name__ == "__main__":
    unittest.main()
