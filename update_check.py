"""Check GitHub Releases for a newer DeskCompy build.

The check is opt-in: it runs only when the user opens **Check for updates**.
It makes one HTTPS GET request to GitHub's public latest-release endpoint with
a plain User-Agent (no account, no machine id, no telemetry). It never
downloads or installs anything; links open in the user's browser. When the
network or GitHub is unavailable, the check returns ``None`` and the dialog
shows an offline message.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any

try:
    from urllib.error import HTTPError, URLError
    from urllib.request import Request, urlopen
except Exception:  # pragma: no cover - non-standard library fallback
    Request = None  # type: ignore[assignment]
    urlopen = None  # type: ignore[assignment]
    URLError = Exception  # type: ignore[assignment]
    HTTPError = Exception  # type: ignore[assignment]

from paths import VERSION as _APP_VERSION

REPO = "akhi-mohammmed-o7/DeskCompy"
LATEST_API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE_URL = f"https://github.com/{REPO}/releases"
USER_AGENT = f"DeskCompy/{_APP_VERSION} (Windows; update checker)"
NETWORK_TIMEOUT = 15.0
MAX_RESPONSE_BYTES = 512_000

log = logging.getLogger("lumen.update_check")


@dataclass(frozen=True)
class ReleaseInfo:
    tag: str
    name: str
    body: str
    published_at: str
    setup_url: str
    portable_url: str
    checksums_url: str
    release_url: str
    is_prerelease: bool
    is_draft: bool


def parse_version(value: str) -> tuple[int, ...]:
    value = (value or "").strip()
    if value.lower().startswith("v"):
        value = value[1:]
    m = re.match(r"^(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?\s*$", value)
    if not m:
        return ()
    parts = [int(p) if p else 0 for p in m.groups()]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def version_cmp(a: str, b: str) -> int:
    ka = parse_version(a)
    kb = parse_version(b)
    if ka == kb:
        return 0
    if not ka:
        return -1
    if not kb:
        return 1
    return -1 if ka < kb else 1


def _request(url: str, timeout: float = NETWORK_TIMEOUT) -> bytes:
    if Request is None:
        raise URLError("urllib.request is not available")
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read(MAX_RESPONSE_BYTES + 1)
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("Update response is too large")
    return raw


def _safe_url(value: Any) -> str:
    """Return a trusted HTTPS GitHub URL or an empty string."""
    if not isinstance(value, str):
        return ""
    url = value.strip()
    if not url.startswith("https://github.com/"):
        return ""
    if any(ch.isspace() or ord(ch) < 32 for ch in url):
        return ""
    return url


def _pick_asset(assets: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    for asset in assets:
        if isinstance(asset, dict) and (asset.get("name") or "") == name:
            return asset
    return None


def parse_release_payload(data: Any) -> ReleaseInfo:
    """Turn a GitHub release JSON object into a ``ReleaseInfo``.

    Raises ``ValueError`` when the payload is not a usable release object.
    """
    if not isinstance(data, dict):
        raise ValueError("Release response is not a JSON object")

    tag = data.get("tag_name")
    if not isinstance(tag, str) or not tag.strip():
        raise ValueError("Release response has no tag_name")
    tag = tag.strip()[:100]

    name_value = data.get("name")
    name = (
        name_value.strip()[:200]
        if isinstance(name_value, str) and name_value.strip()
        else tag
    )
    body = data.get("body") if isinstance(data.get("body"), str) else ""
    body = body[:20_000]
    published_at = data.get("published_at") if isinstance(data.get("published_at"), str) else ""
    published_at = published_at[:80]

    assets_raw = data.get("assets")
    assets = assets_raw if isinstance(assets_raw, list) else []
    setup_asset = _pick_asset(assets, "DeskCompy-Setup.exe")
    portable_asset = _pick_asset(assets, "DeskCompy-Portable.zip")
    checksum_asset = _pick_asset(assets, "SHA256SUMS.txt")

    release_url = _safe_url(data.get("html_url")) or RELEASES_PAGE_URL

    return ReleaseInfo(
        tag=tag,
        name=name,
        body=body,
        published_at=published_at,
        setup_url=_safe_url((setup_asset or {}).get("browser_download_url")),
        portable_url=_safe_url((portable_asset or {}).get("browser_download_url")),
        checksums_url=_safe_url((checksum_asset or {}).get("browser_download_url")),
        release_url=release_url,
        is_prerelease=bool(data.get("prerelease")),
        is_draft=bool(data.get("draft")),
    )


def latest_release() -> ReleaseInfo:
    """Fetch the latest published non-draft non-prerelease release.

    GitHub's ``/releases/latest`` endpoint already excludes drafts and
    prereleases; flags are still parsed and checked by ``UpdateCheck``.
    """
    raw = _request(LATEST_API_URL)
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("Release response is not valid JSON") from exc
    return parse_release_payload(data)


def latest_release_or_none() -> ReleaseInfo | None:
    """Return the latest release, or ``None`` on any failure."""
    try:
        return latest_release()
    except Exception as exc:
        log.warning("Update check failed: %s", _exc_summary(exc), exc_info=True)
        return None


def _exc_summary(exc: BaseException | None = None) -> str:
    if exc is None:
        return "unknown error"
    text = str(exc).strip()
    return (text or exc.__class__.__name__)[:120]


class UpdateCheck:
    """Pure logic for comparing the installed version against the latest release."""

    def __init__(self, installed_version: str) -> None:
        self.installed_version = (installed_version or "").strip()

    def available(self, release: ReleaseInfo | None) -> bool:
        if release is None or release.is_draft or release.is_prerelease:
            return False
        if not parse_version(release.tag):
            return False
        return version_cmp(self.installed_version, release.tag) < 0

    def up_to_date(self, release: ReleaseInfo | None) -> bool:
        if release is None or release.is_draft or release.is_prerelease:
            return False
        if not parse_version(release.tag):
            return False
        return version_cmp(self.installed_version, release.tag) >= 0
