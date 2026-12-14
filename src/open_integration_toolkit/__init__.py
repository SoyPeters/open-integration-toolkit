"""Small, dependency-free primitives for integration workflows."""
from .consent import ConsentEvent, ConsentStore, EventConflict, EventReceipt, Result

__all__ = ["ConsentEvent", "ConsentStore", "EventConflict", "EventReceipt", "Result"]
__version__ = "0.3.0"
