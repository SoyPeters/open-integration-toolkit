"""A local, narrowly scoped, read-only MCP consent checker.

The administrator binds the tool to exactly one subject and scope.
No agent-provided database paths, identifiers, or writes are accepted.
"""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from .consent import ConsentEvent


def create_server(path: str | Path, *, subject: str, scope: str):
    """Create an MCP server bound to an existing, trusted SQLite file."""
    from mcp.server import MCPServer

    ConsentEvent("config-validation", subject, scope, 1, False)
    db = Path(path).expanduser().resolve(strict=True)
    if not db.is_file():
        raise ValueError("consent database must be an existing regular file")
    uri = db.as_uri() + "?mode=ro"

    server = MCPServer("Open Integration Toolkit")

    @server.tool()
    def check_consent() -> dict[str, bool]:
        """Check the configured subject and scope. Unknown consent is denied.

        This is an advisory snapshot, not authorization to dispatch a message.
        A separate dispatch-time check and coordination mechanism are required.
        """
        try:
            with closing(sqlite3.connect(uri, uri=True, timeout=5)) as conn:
                conn.execute("PRAGMA query_only=ON")
                row = conn.execute(
                    "SELECT granted FROM consent_state WHERE subject=? AND scope=?",
                    (subject, scope),
                ).fetchone()
                if row is not None and (type(row[0]) is not int or row[0] not in (0, 1)):
                    return {"granted": False, "available": False}
                return {"granted": row is not None and row[0] == 1, "available": True}
        except sqlite3.Error:
            # Do not expose database paths, raw errors, or identifiers.
            return {"granted": False, "available": False}

    return server


def main() -> None:
    """Run only over local stdio; configuration belongs to the trusted host."""
    try:
        from mcp.server import MCPServer  # noqa: F401
    except ImportError:
        raise SystemExit("Install the optional MCP dependency: pip install '.[mcp]'") from None
    try:
        server = create_server(os.environ["OIT_CONSENT_DB"],
                               subject=os.environ["OIT_SUBJECT"],
                               scope=os.environ["OIT_SCOPE"])
    except (KeyError, ValueError, OSError):
        raise SystemExit("Configure an existing database, subject and scope via OIT_* variables") from None
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
