"""The failure type every semantic-import operation raises."""

from __future__ import annotations

from oparel.errors import OparelError


class SemanticFailure(OparelError):
    """Raised when a semantic operation is rejected."""
