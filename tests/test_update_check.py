"""Offline tests for the GitHub release update checker."""

from __future__ import annotations

import json
import os
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import update_check  # noqa: E402
from update_check import (  # noqa: E402
    ReleaseInfo,
    UpdateCheck,
    latest_release,
    latest_release_or_none,
    parse_release_payload,
    parse_version,
    version_cmp,
)

_APP = None


def _payload(**overrides) -> dict:
    data = {
        "tag_name": "v1.6.2",
        "name": "DeskCompy 1.6.2",
        "body": "# DeskCompy 1.6.2\n\nRelease notes.",
        "published_at": "2026-12-15T00:00:00Z",
        "html_url": "https://github.com/akhi-mohammmed-o7/DeskCompy/releases/tag/v1.6.2",
        "prerelease": False,
        "draft": False,
        "assets": [
            {
                "name": "DeskCompy-Setup.exe",
                "browser_download_url": "https://github.com/akhi-mohammmed-o7/DeskCompy/releases/download/v1.6.2/DeskCompy-Setup.exe",
            },
            {
                "name": "DeskCompy-Portable.zip",
                "browser_download_url": "https://github.com/akhi-mohammmed-o7/DeskCompy/releases/download/v1.6.2/DeskCompy-Portable.zip",
            },
            {
                "name": "SHA256SUMS.txt",
                "browser_download_url": "https://github.com/akhi-mohammmed-o7/DeskCompy/releases/download/v1.6.2/SHA256SUMS.txt",
            },
        ],
    }
    data.update(overrides)
    return data


class _FakeResponse:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args) -> None:
        return None

    def read(self, size: int = -1) -> bytes:
        return self._body if size < 0 else self._body[:size]


class VersionTests(unittest.TestCase):
    def test_prefix_and_invalid_versions(self) -> None:
        self.assertEqual(parse_version("v1.6.2"), (1, 6, 2))
        self.assertEqual(parse_version("V1.6.2"), (1, 6, 2))
        self.assertEqual(parse_version("1.6.2.0"), (1, 6, 2))
        self.assertEqual(parse_version("not a version"), ())
        self.assertEqual(version_cmp("1.6.10", "1.6.2"), 1)

    def test_installed_161_published_162_is_update(self) -> None:
        release = ReleaseInfo(
            tag="v1.6.2", name="", body="", published_at="", setup_url="",
            portable_url="", checksums_url="", release_url="", is_prerelease=False, is_draft=False,
        )
        chk = UpdateCheck("1.6.1")
        self.assertTrue(chk.available(release))
        self.assertFalse(chk.up_to_date(release))

    def test_installed_162_published_162_is_current(self) -> None:
        release = parse_release_payload(_payload())
        chk = UpdateCheck("1.6.2")
        self.assertFalse(chk.available(release))
        self.assertTrue(chk.up_to_date(release))

    def test_installed_newer_than_published(self) -> None:
        release = parse_release_payload(_payload(tag_name="v1.6.2"))
        chk = UpdateCheck("1.6.3")
        self.assertFalse(chk.available(release))
        self.assertTrue(chk.up_to_date(release))
        chk2 = UpdateCheck("2.0.0")
        self.assertFalse(chk2.available(release))
        self.assertTrue(chk2.up_to_date(release))

    def test_draft_and_prerelease_not_updates(self) -> None:
        for flags in ({"prerelease": True}, {"draft": True}):
            release = parse_release_payload(_payload(**flags))
            self.assertFalse(UpdateCheck("1.6.1").available(release))
            self.assertFalse(UpdateCheck("1.6.1").up_to_date(release))

    def test_invalid_release_tag_is_not_available_or_current(self) -> None:
        release = parse_release_payload(_payload(tag_name="not-a-version"))
        self.assertFalse(UpdateCheck("1.6.1").available(release))
        self.assertFalse(UpdateCheck("1.6.1").up_to_date(release))
        self.assertFalse(UpdateCheck("1.6.2").up_to_date(release))


class PayloadTests(unittest.TestCase):
    def test_selects_exact_assets_and_allows_missing_installer(self) -> None:
        release = parse_release_payload(_payload(
            assets=[{"name": "DeskCompy-Portable.zip",
                     "browser_download_url": "https://github.com/x/y/releases/download/v1.6.2/DeskCompy-Portable.zip"}]
        ))
        self.assertEqual(release.setup_url, "")
        self.assertTrue(release.portable_url.endswith("DeskCompy-Portable.zip"))
        self.assertEqual(release.checksums_url, "")

    def test_missing_assets_field_is_safe(self) -> None:
        data = _payload()
        del data["assets"]
        release = parse_release_payload(data)
        self.assertEqual((release.setup_url, release.portable_url, release.checksums_url), ("", "", ""))

    def test_untrusted_urls_and_fields_are_ignored(self) -> None:
        release = parse_release_payload(_payload(
            html_url="javascript:alert(1)",
            assets=[{"name": "DeskCompy-Setup.exe", "browser_download_url": "http://evil.invalid/x.exe"}],
        ))
        self.assertEqual(release.setup_url, "")
        self.assertEqual(release.release_url, update_check.RELEASES_PAGE_URL)

    def test_invalid_payloads_raise_value_error(self) -> None:
        for bad in (None, [], "x", {}, {"tag_name": 123}, {"tag_name": "  "}):
            with self.assertRaises(ValueError):
                parse_release_payload(bad)

    def test_long_display_fields_are_capped(self) -> None:
        release = parse_release_payload(
            _payload(
                name="n" * 1000,
                body="b" * 30000,
                published_at="p" * 500,
            )
        )
        self.assertEqual(len(release.name), 200)
        self.assertEqual(len(release.body), 20000)
        self.assertEqual(len(release.published_at), 80)

    def test_request_sends_only_user_agent_and_fixed_url(self) -> None:
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            captured["headers"] = dict(req.header_items())
            captured["timeout"] = timeout
            return _FakeResponse(json.dumps(_payload()).encode("utf-8"))

        with mock.patch.object(update_check, "urlopen", side_effect=fake_urlopen):
            release = latest_release()

        self.assertEqual(captured["url"], update_check.LATEST_API_URL)
        self.assertEqual(set(captured["headers"].keys()), {"User-agent"})
        self.assertEqual(captured["headers"]["User-agent"], update_check.USER_AGENT)
        self.assertEqual(release.tag, "v1.6.2")
        self.assertNotIn("token", captured["url"].lower())

    def test_invalid_json_returns_none(self) -> None:
        with mock.patch.object(update_check, "urlopen", return_value=_FakeResponse(b"<html>nope</html>")):
            self.assertIsNone(latest_release_or_none())

    def test_incomplete_json_returns_none(self) -> None:
        with mock.patch.object(update_check, "urlopen", return_value=_FakeResponse(b"{}")):
            self.assertIsNone(latest_release_or_none())

    def test_offline_and_timeout_return_none_without_raising(self) -> None:
        errors = [
            TimeoutError("timed out"),
            OSError("network unreachable"),
            update_check.URLError("offline"),
        ]
        for exc in errors:
            with mock.patch.object(update_check, "urlopen", side_effect=exc):
                self.assertIsNone(latest_release_or_none())

    def test_http_error_returns_none(self) -> None:
        with mock.patch.object(update_check, "urlopen", side_effect=update_check.HTTPError(
            update_check.LATEST_API_URL, 403, "rate limited", {}, None
        )):
            self.assertIsNone(latest_release_or_none())

    def test_oversized_response_is_rejected(self) -> None:
        with mock.patch.object(update_check, "urlopen", return_value=_FakeResponse(b"x" * (update_check.MAX_RESPONSE_BYTES + 10))):
            self.assertIsNone(latest_release_or_none())

    def test_extreme_versions_and_up_to_date_newer_installed(self) -> None:
        self.assertEqual(version_cmp("1.6.2", "1.6.2"), 0)
        self.assertEqual(version_cmp("1.6.2.1", "1.6.2"), 1)
        self.assertEqual(version_cmp("", "1.6.2"), -1)

    def test_frozen_paths_do_not_change_update_url(self) -> None:
        with mock.patch.object(sys, "frozen", True, create=True), \
             mock.patch.object(sys, "executable", r"C:\\Program Files\\DeskCompy\\DeskCompy.exe"):
            self.assertTrue(update_check.LATEST_API_URL.startswith("https://api.github.com/"))
            self.assertIsNotNone(parse_release_payload(_payload()))


class UpdateDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        global _APP
        from PyQt6.QtWidgets import QApplication

        _APP = QApplication.instance() or QApplication([])

    def _wait_for(self, dialog, timeout: float = 5.0) -> None:
        from PyQt6.QtWidgets import QApplication

        deadline = time.monotonic() + timeout
        while dialog._release is None and dialog._running and time.monotonic() < deadline:
            QApplication.processEvents()
            time.sleep(0.01)
        QApplication.processEvents()

    def test_check_is_non_blocking_and_shows_update(self) -> None:
        import ui_engine

        release = parse_release_payload(_payload())
        release = ReleaseInfo(
            tag=release.tag, name=release.name, body="Notes.", published_at=release.published_at,
            setup_url=release.setup_url, portable_url=release.portable_url,
            checksums_url=release.checksums_url, release_url=release.release_url,
            is_prerelease=False, is_draft=False,
        )

        def slow_fetch():
            time.sleep(0.25)
            return release

        with mock.patch.object(ui_engine, "latest_release_or_none", side_effect=slow_fetch), \
             mock.patch.object(ui_engine, "VERSION", "1.6.1"):
            start = time.monotonic()
            dialog = ui_engine.UpdateCheckerDialog()
            elapsed = time.monotonic() - start
            self.assertLess(elapsed, 0.2)
            self.assertTrue(dialog._running)
            self._wait_for(dialog)
            self.assertIn("update is available", dialog.status.text())
            self.assertTrue(dialog.download_button.isEnabled())

    def test_missing_installer_asset_disables_download(self) -> None:
        import ui_engine

        release = ReleaseInfo(
            tag="v1.6.2", name="DeskCompy 1.6.2", body="", published_at="",
            setup_url="", portable_url="", checksums_url="",
            release_url="https://github.com/akhi-mohammmed-o7/DeskCompy/releases/tag/v1.6.2",
            is_prerelease=False, is_draft=False,
        )
        with mock.patch.object(ui_engine, "latest_release_or_none", return_value=release), \
             mock.patch.object(ui_engine, "VERSION", "1.6.1"):
            dialog = ui_engine.UpdateCheckerDialog()
            self._wait_for(dialog)
            self.assertFalse(dialog.download_button.isEnabled())
            self.assertIn("asset", dialog.download_button.toolTip())

    def test_offline_shows_clear_message(self) -> None:
        import ui_engine

        with mock.patch.object(ui_engine, "latest_release_or_none", return_value=None), \
             mock.patch.object(ui_engine, "VERSION", "1.6.2"):
            dialog = ui_engine.UpdateCheckerDialog()
            self._wait_for(dialog)
            self.assertIn("Could not reach GitHub", dialog.status.text())
            self.assertFalse(dialog.download_button.isEnabled())


if __name__ == "__main__":
    unittest.main()
