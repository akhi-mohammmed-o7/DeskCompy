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

REPO = "akhi-mohammmed-o7/DeskCompy"
LATEST_API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE_URL = f"https://github.com/{REPO}/releases"
USER_AGENT = "DeskCompy/1.6.2 (Windows; update checker)"
NETWORK_TIMEOUT = 15.0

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
        return resp.read()


def _pick_asset(assets: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    for asset in assets:
        if (asset.get("name") or "") == name:
            return asset
    return None


def latest_release() -> ReleaseInfo:
    """Fetch the latest published non-draft non-prerelease release.

    Returns a :class:`ReleaseInfo` with asset download URLs taken from the
    actual published release, not from a fixed or guessed URL.
    """
    raw = _request(LATEST_API_URL)
    data = json.loads(raw)

    tag = data.get("tag_name") or ""
    name = data.get("name") or ""
    body = data or ""
    body = data.get("body") or ""
    published_at = data.get("published_at") or ""

    prerelease = bool(data.get("prerelease"))
    draft = bool(data.get("draft"))

    assets = data.get("assets") or []
    setup_asset = _pick_asset(assets, "DeskCompy-Setup.exe")
    portable_asset = _pick_asset(assets, "DeskCompy-Portable.zip")
    checksum_asset = _pick_asset(assets, "SHA256SUMS.txt")

    return ReleaseInfo(
        tag=tag,
        name=name.strip(),
        body=body,
        published_at=published_at,
        setup_url=(setup_asset or {}).get("browser_download_url") or "",
        portable_url=(portable_asset or {}).get("browser_download_url") or "",
        checksums_url=(checksum_asset or {}).get("browser_download_url") or "",
        release_url=data.get("html_url") or RELEASES_PAGE_URL,
        is_prerelease=prerelease,
        is_draft=draft,
    )


def latest_release_or_none() -> ReleaseInfo | None:
    """Return the latest release, or ``None`` on any failure."""
    try:
        return latest_release()
    except Exception:
        log.warning("Update check failed: %s", _exc_summary(), exc_info=True)
        return None


def _exc_summary() -> str:
    try:
        raise Exception("placeholder")
    except Exception as exc:
        return str(exc)[:120] or "unknown error"


class UpdateCheck:
    """Pure logic for comparing the installed version against the latest release."""

    def __init__(self, installed_version: str) -> None:
        self.installed_version = (installed_version or "").strip()

    def available(self, release: ReleaseInfo | None) -> bool:
        if release is None:
            return False
        if release.is_draft or release.is_prerelease:
            return False
        return version_cmp(self.installed_version, release.tag) < 0

    def up_to_date(self, release: ReleaseInfo | None) -> bool:
        if release is None:
            return False
        if release.is_draft or release.is_prerelease:
            return False
        return version_cmp(self.installed_version, release.tag) >= 0
