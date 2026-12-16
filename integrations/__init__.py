"""Built-in environment integrations for DeskCompy.

Only trusted, in-repository integrations live here.  There is no plugin
loader, no dynamic import of user files, and no code download.  Platform
details stay in backend modules (for example ``media_winrt``); the Qt-facing
manager and UI are imported explicitly where they are needed so settings and
tests can use the pure modules without a display.
"""

from .base import INTEGRATION_IDS
from .environments import (
    DEFAULT_ENVIRONMENT_PRIORITY,
    ENVIRONMENT_KEYS,
    IMPLEMENTED_ENVIRONMENTS,
)

__all__ = [
    "INTEGRATION_IDS",
    "DEFAULT_ENVIRONMENT_PRIORITY",
    "ENVIRONMENT_KEYS",
    "IMPLEMENTED_ENVIRONMENTS",
]
