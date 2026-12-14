# Changelog

## 0.3.0 (development)

- Optional FastAPI adapter for authenticated consent events with explicit sender authorization, bounded body and generic errors.
- Trusted event receipt lookup and bounded local retries for SQLite contention.
- Synthetic HTTP examples, automation integration patterns and dependency audit workflow.
- Integration and regression tests.

## 0.2.0 (prototype)

- Optional read-only MCP adapter for a configured subject and scope, with protocol-level and stdio tests.

- Experimental HMAC-SHA256 consent webhook verification with timestamp tolerance, strict JSON and body-size validation.
- Additional authentication, replay, conflict and malformed-payload regression tests.
- Custom webhook protocol documentation and updated vulnerability reporting instructions.

## 0.1.0 (initial prototype)

- Initial SQLite-backed versioned consent module.
- Duplicate and conflicting event detection, scope isolation and stale-event protection.
- Local unittest suite and synthetic example.
- English and Spanish documentation and MIT license.
