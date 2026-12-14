"""Apply versioned consent events atomically with SQLite."""
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import sqlite3


class EventConflict(ValueError):
    """An event ID or subject/scope/version was reused inconsistently."""


class Result(str, Enum):
    APPLIED = "applied"
    DUPLICATE = "duplicate"
    STALE = "stale"
    REDUNDANT = "redundant"


@dataclass(frozen=True, slots=True)
class ConsentEvent:
    event_id: str
    subject: str
    scope: str
    version: int
    granted: bool

    def __post_init__(self):
        for name in ("event_id", "subject", "scope"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 256 or value != value.strip():
                raise ValueError(f"{name} must be a nonempty trimmed string of at most 256 characters")
            try:
                value.encode("utf-8", errors="strict")
            except UnicodeEncodeError as exc:
                raise ValueError(f"{name} must contain valid Unicode") from exc
        if type(self.version) is not int or not 1 <= self.version <= 2**63 - 1:
            raise ValueError("version must be a positive SQLite-compatible integer")
        if type(self.granted) is not bool:
            raise ValueError("granted must be a bool")


@dataclass(frozen=True, slots=True)
class EventReceipt:
    """Recorded outcome of the original delivery; not current consent."""
    event: ConsentEvent
    result: Result


class ConsentStore:
    """Persistent state; each call uses its own connection and transaction.

    Use a local file database, not ':memory:'. Versions must come from one
    authoritative, monotonically increasing sequence per subject/scope.
    """
    def __init__(self, path: str | Path):
        self.path = str(path)
        if not self.path or self.path == ":memory:":
            raise ValueError("a persistent SQLite file path is required")
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS consent_state (
                    subject TEXT NOT NULL, scope TEXT NOT NULL,
                    version INTEGER NOT NULL, granted INTEGER NOT NULL CHECK(granted IN (0,1)),
                    PRIMARY KEY(subject, scope)
                );
                CREATE TABLE IF NOT EXISTS consent_events (
                    event_id TEXT PRIMARY KEY, subject TEXT NOT NULL, scope TEXT NOT NULL,
                    version INTEGER NOT NULL, granted INTEGER NOT NULL CHECK(granted IN (0,1)),
                    result TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS consent_events_version
                    ON consent_events(subject, scope, version);
            """)

    def _connect(self):
        # The sqlite context manager commits or rolls back, but does not close.
        return _ClosingConnection(self.path)

    def apply(self, event: ConsentEvent) -> Result:
        if not isinstance(event, ConsentEvent):
            raise TypeError("event must be a ConsentEvent")
        payload = (event.subject, event.scope, event.version, int(event.granted))
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                "SELECT subject, scope, version, granted FROM consent_events WHERE event_id=?",
                (event.event_id,),
            ).fetchone()
            if existing is not None:
                if existing != payload:
                    raise EventConflict("event_id already has a different payload")
                return Result.DUPLICATE
            same_version = conn.execute(
                "SELECT granted FROM consent_events WHERE subject=? AND scope=? AND version=? LIMIT 1",
                payload[:3],
            ).fetchone()
            if same_version is not None and same_version[0] != payload[3]:
                raise EventConflict("consent version has conflicting values")
            current = conn.execute(
                "SELECT version, granted FROM consent_state WHERE subject=? AND scope=?", payload[:2]
            ).fetchone()
            if current is not None and event.version < current[0]:
                result = Result.STALE
            elif current is not None and event.version == current[0]:
                if current[1] != payload[3]:
                    raise EventConflict("current consent version has conflicting values")
                result = Result.REDUNDANT
            else:
                conn.execute("""INSERT INTO consent_state(subject, scope, version, granted)
                    VALUES (?, ?, ?, ?) ON CONFLICT(subject, scope) DO UPDATE SET
                    version=excluded.version, granted=excluded.granted""", payload)
                result = Result.APPLIED
            conn.execute("INSERT INTO consent_events VALUES (?, ?, ?, ?, ?, ?)",
                         (event.event_id, *payload, result.value))
            return result

    def get_receipt(self, event_id: str) -> EventReceipt | None:
        """Look up the original outcome by ID in trusted application code.

        Receipts contain potentially personal data. Do not expose this
        method directly to unauthenticated callers or AI agents.
        """
        with self._connect() as conn:
            row = conn.execute(
                "SELECT event_id, subject, scope, version, granted, result "
                "FROM consent_events WHERE event_id=?", (event_id,)
            ).fetchone()
        if row is None:
            return None
        eid, subject, scope, version, granted, result = row
        if type(granted) is not int or granted not in (0, 1):
            raise ValueError("invalid stored consent value")
        return EventReceipt(ConsentEvent(eid, subject, scope, version, bool(granted)),
                            Result(result))

    def is_granted(self, subject: str, scope: str) -> bool:
        """Unknown consent returns False; database errors propagate to caller."""
        with self._connect() as conn:
            row = conn.execute("SELECT granted FROM consent_state WHERE subject=? AND scope=?",
                               (subject, scope)).fetchone()
            return row is not None and row[0] == 1


class _ClosingConnection:
    def __init__(self, path: str):
        self.path = path

    def __enter__(self):
        self.conn = sqlite3.connect(self.path, timeout=10)
        return self.conn

    def __exit__(self, exc_type, exc, tb):
        try:
            return self.conn.__exit__(exc_type, exc, tb)
        finally:
            self.conn.close()
