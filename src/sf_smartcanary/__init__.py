"""SmartCanary: a weakness canary for lattice cryptography.

Scores a lattice basis for exploitable structure (deviation from rigidity). A distinguisher / canary, NOT a break
of secure schemes: a correctly generated ML-KEM instance is rigid by design, and a passing score is never a proof
of security.
"""
from ._version import __version__
from .detector import scan, measure, Report, FLAG_THRESHOLD
from . import scoring

__all__ = ["scan", "measure", "Report", "FLAG_THRESHOLD", "scoring", "__version__"]
