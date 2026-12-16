"""Feedback & Support destinations, kept honest and local.

DeskCompy never submits feedback by itself. Each category opens a destination
in the user's own browser (or mail client for private feedback) after the
dialog explains where it goes. Nothing is attached automatically: no files,
screenshots, media titles, logs, usernames or device identifiers.

Private feedback reuses the project's owner-provided address when one exists.
No address is invented here; while ``PRIVATE_FEEDBACK_EMAIL`` is empty the
private option is visibly unavailable.
"""

from __future__ import annotations

import platform
import sys
from dataclasses import dataclass

REPO_URL = "https://github.com/akhi-mohammmed-o7/DeskCompy"
ISSUES_NEW_URL = f"{REPO_URL}/issues/new"
DISCUSSIONS_URL = f"{REPO_URL}/discussions"
RELEASES_URL = f"{REPO_URL}/releases"

# Owner action: set a verified project contact address here to enable the
# private-feedback option. Leave empty while none is verified.
PRIVATE_FEEDBACK_EMAIL = ""

# Set to True only after GitHub Discussions is enabled for the repository.
# Not enabled by this script: it is a repository setting on GitHub.
DISCUSSIONS_ENABLED = False


@dataclass(frozen=True)
class Category:
    key: str
    label: str
    description: str
    template: str = ""
    url: str = ""
    private: bool = False


CATEGORIES: tuple[Category, ...] = (
    Category(
        key="bug",
        label="Report a bug",
        description=(
            "Something went wrong or looks broken. Opens a public GitHub issue "
            "form. You choose what to write."
        ),
        template="bug_report.yml",
        url=f"{ISSUES_NEW_URL}?template=bug_report.yml",
    ),
    Category(
        key="feature",
        label="Suggest a feature",
        description=(
            "An idea for a new feature or improvement. Opens a public GitHub "
            "issue form. You choose what to write."
        ),
        template="feature_request.yml",
        url=f"{ISSUES_NEW_URL}?template=feature_request.yml",
    ),
    Category(
        key="general",
        label="Complaint or general feedback",
        description=(
            "A complaint, a kind word, or general thoughts. Opens a public "
            "GitHub issue form. You choose what to write."
        ),
        template="general_feedback.yml",
        url=f"{ISSUES_NEW_URL}?template=general_feedback.yml",
    ),
    Category(
        key="private",
        label="Private feedback",
        description=(
            "Feedback that should not appear publicly. Uses the project's "
            "configured private contact address; nothing is sent by DeskCompy."
        ),
        private=True,
    ),
)

BY_KEY: dict[str, Category] = {category.key: category for category in CATEGORIES}

PRIVACY_NOTE = (
    "DeskCompy does not send anything from this dialog. Public options open "
    "GitHub in your browser. Private feedback opens your email app. Nothing "
    "is attached: no files, screenshots, song titles, logs, usernames, paths "
    "or device IDs."
)


def private_feedback_available() -> bool:
    return bool(PRIVATE_FEEDBACK_EMAIL.strip())


def private_feedback_address() -> str:
    return PRIVATE_FEEDBACK_EMAIL.strip()


def issue_url(key: str) -> str:
    """The public GitHub destination for a public category, or ``""``."""
    category = BY_KEY.get(key)
    return category.url if category is not None and not category.private else ""


def private_feedback_url(subject: str = "DeskCompy feedback") -> str | None:
    """A ``mailto:`` link for private feedback, or ``None`` when unconfigured."""
    address = private_feedback_address()
    if not address or "@" not in address or any(char in address for char in " \t\r\n"):
        return None
    # No body and no diagnostics are prefilled: the user writes it themselves.
    clean_subject = " ".join(subject.split())[:80] or "DeskCompy feedback"
    return f"mailto:{address}?subject={clean_subject.replace(' ', '%20')}"


def discussions_url() -> str:
    return DISCUSSIONS_URL


def app_info_text(version: str) -> str:
    """Minimal diagnostics the user may copy on purpose.

    Contains only the app version and the Windows version. No username,
    home path, machine name, settings content or media details.
    """
    lines = [f"DeskCompy {version}"]
    try:
        system = platform.system() or "Unknown OS"
        release = platform.release() or ""
        lines.append(f"OS: {system} {release}".strip())
        if sys.platform == "win32":
            try:
                lines.append(f"Windows build: {platform.version()}")
            except Exception:
                pass
    except Exception:
        pass
    return "\n".join(lines)
