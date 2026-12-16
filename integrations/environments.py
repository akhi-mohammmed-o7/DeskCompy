"""Environment categories and the single-primary-environment rule.

Only Music has an integration today.  The other four categories are defined so
their settings, priority list and future integrations have a stable home, but
they are explicitly marked ``implemented=False`` and can never be activated,
listed as connected, or presented as working.

The arbiter is a pure function: given which environments are active, the
user's manual choice and priority order, it returns exactly one primary
environment (or an empty string).  That makes conflict resolution testable
without Qt, timers, or Windows APIs.
"""

from __future__ import annotations

from dataclasses import dataclass

MUSIC = "music"
STUDY = "study"
GAMING = "gaming"
DEVELOPMENT = "development"
ENTERTAINMENT = "entertainment"


@dataclass(frozen=True)
class EnvironmentSpec:
    key: str
    label: str
    description: str
    implemented: bool


ENVIRONMENTS: dict[str, EnvironmentSpec] = {
    MUSIC: EnvironmentSpec(
        MUSIC,
        "Music",
        "Windows media sessions, playback controls and buddy dancing.",
        True,
    ),
    STUDY: EnvironmentSpec(
        STUDY,
        "Study",
        "Planned. No automatic study detection is implemented yet.",
        False,
    ),
    GAMING: EnvironmentSpec(
        GAMING,
        "Gaming",
        "Planned. No game detection is implemented yet.",
        False,
    ),
    DEVELOPMENT: EnvironmentSpec(
        DEVELOPMENT,
        "Development / Work",
        "Planned. No editor or build detection is implemented yet.",
        False,
    ),
    ENTERTAINMENT: EnvironmentSpec(
        ENTERTAINMENT,
        "Entertainment",
        "Planned. No video or streaming detection is implemented yet.",
        False,
    ),
}

# The brief's ordering.  Users can reorder the implemented entries; the
# planned entries stay in the list so their future placement is predictable.
DEFAULT_ENVIRONMENT_PRIORITY: tuple[str, ...] = (
    MUSIC,
    STUDY,
    GAMING,
    DEVELOPMENT,
    ENTERTAINMENT,
)

ENVIRONMENT_KEYS: tuple[str, ...] = tuple(ENVIRONMENTS)
IMPLEMENTED_ENVIRONMENTS: tuple[str, ...] = tuple(
    key for key, spec in ENVIRONMENTS.items() if spec.implemented
)


def environment_label(key: str) -> str:
    spec = ENVIRONMENTS.get(key)
    return spec.label if spec is not None else ""


def is_implemented(key: str) -> bool:
    spec = ENVIRONMENTS.get(key)
    return bool(spec and spec.implemented)


def normalise_priority(values: object) -> list[str]:
    """A stable, deduplicated priority list containing every known key.

    Unknown keys are dropped, implemented defaults fill any gaps, and the
    result always has the same shape so settings comparisons and tests are
    deterministic.
    """
    ordered: list[str] = []
    if isinstance(values, (list, tuple)):
        for value in values:
            if isinstance(value, str) and value in ENVIRONMENTS and value not in ordered:
                ordered.append(value)
    for key in DEFAULT_ENVIRONMENT_PRIORITY:
        if key not in ordered:
            ordered.append(key)
    return ordered


def normalise_app_priority(values: object, *, limit: int = 32) -> list[str]:
    """Bounded, deduplicated application (AUMID) priority list."""
    ordered: list[str] = []
    if isinstance(values, (list, tuple)):
        for value in values:
            if not isinstance(value, str):
                continue
            candidate = value.strip()
            if not candidate or len(candidate) > 200 or candidate in ordered:
                continue
            ordered.append(candidate)
            if len(ordered) >= limit:
                break
    return ordered


def resolve(
    active: dict[str, bool],
    manual: str,
    priority: object,
    *,
    available: tuple[str, ...] = IMPLEMENTED_ENVIRONMENTS,
) -> str:
    """Return the one environment that may control the buddy.

    A manual choice wins over automatic selection, but only for an environment
    that is implemented and available.  Otherwise the highest-priority active
    environment wins.  An empty string means the buddy keeps its normal,
    rhythm-driven behaviour.
    """
    if manual and manual in available and is_implemented(manual):
        return manual
    for key in normalise_priority(priority):
        if key in available and is_implemented(key) and active.get(key):
            return key
    return ""
