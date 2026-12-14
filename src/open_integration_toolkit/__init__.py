"""Small, dependency-free primitives for integration workflows."""
from .consent import ConsentEvent, ConsentStore, EventConflict, Result

__all__ = ["ConsentEvent", "ConsentStore", "EventConflict", "Result"]
__version__ = "0.2.0"
