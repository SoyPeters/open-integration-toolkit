"""Bounded retries for SQLite contention, not external side effects."""
import math
import sqlite3
import time

from .consent import ConsentEvent, ConsentStore, Result


def apply_with_retry(store: ConsentStore, event: ConsentEvent, *,
                     attempts: int = 3, initial_delay: float = 0.05) -> Result:
    """Retry only SQLite BUSY/LOCKED errors for the same immutable event.

    Each attempt has the store's SQLite connection timeout. This is not a
    total deadline. No retry occurs for conflicts or unknown error codes.
    A successful retry can return DUPLICATE if the event was already stored.
    """
    if type(attempts) is not int or not 1 <= attempts <= 5:
        raise ValueError("attempts must be an integer between 1 and 5")
    if (type(initial_delay) not in (int, float)
            or not 0 <= initial_delay <= 1 or not math.isfinite(initial_delay)):
        raise ValueError("initial_delay must be between 0 and 1 seconds")

    for attempt in range(attempts):
        try:
            return store.apply(event)
        except sqlite3.OperationalError as exc:
            code = getattr(exc, "sqlite_errorcode", None)
            if (not isinstance(code, int)
                    or (code & 255) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
                    or attempt == attempts - 1):
                raise
            time.sleep(min(initial_delay * 2**attempt, 1))
    raise AssertionError("unreachable")
