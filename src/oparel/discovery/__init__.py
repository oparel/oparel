"""Optional, resumable discovery runs for coding agents."""

from oparel.discovery.contracts import (
    DiscoveryFailure,
)
from oparel.discovery.programs import (
    DiscoveryProgram,
    DiscoveryTransform,
)
from oparel.discovery.runs import (
    DiscoveryCandidate,
    DiscoveryObservation,
    DiscoveryRun,
)

__all__ = [
    "DiscoveryCandidate",
    "DiscoveryFailure",
    "DiscoveryObservation",
    "DiscoveryProgram",
    "DiscoveryRun",
    "DiscoveryTransform",
]
