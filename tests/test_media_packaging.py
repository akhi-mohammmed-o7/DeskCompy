"""Regression checks for the packaged Windows media-session dependency.

The real failure was a packaged build made in an environment without PyWinRT:
the lazy WinRT imports were missed, the build succeeded, and the Music
integration reported "unavailable" for every player.  These tests keep the
build guard and explicit collection in place and verify that a missing
backend is logged instead of disappearing silently.
"""

from __future__ import annotations

import builtins
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from integrations import media_winrt  # noqa: E402


class PackagingTests(unittest.TestCase):
    def test_spec_requires_and_collects_winrt(self) -> None:
        spec = (ROOT / "deskcompy.spec").read_text(encoding="utf-8")
        for name in (
            "winrt.windows.media.control",
            "winrt.windows.storage.streams",
            "winrt.windows.foundation",
            "winrt.windows.foundation.collections",
        ):
            self.assertIn(name, spec)
        self.assertIn("collect_submodules(\"winrt\")", spec)
        self.assertIn("collect_dynamic_libs(\"winrt\")", spec)
        self.assertIn("requirements.txt", spec)

    def test_missing_winrt_is_reported_and_logged(self) -> None:
        real_import = builtins.__import__

        def blocked(name, *args, **kwargs):
            if name == "winrt" or name.startswith("winrt."):
                raise ImportError("blocked WinRT import for test")
            return real_import(name, *args, **kwargs)

        with mock.patch.object(sys, "platform", "win32"), mock.patch.object(
            builtins, "__import__", side_effect=blocked
        ), self.assertLogs("lumen.integrations.media", level="WARNING") as logs:
            backend, reason = media_winrt.create_backend()

        self.assertIsNone(backend)
        self.assertIn("not installed", reason.lower())
        self.assertTrue(
            any("Media backend unavailable" in line for line in logs.output)
        )


if __name__ == "__main__":
    unittest.main()
