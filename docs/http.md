# HTTP integration (v0.3.0, experimental)

The optional FastAPI adapter receives the toolkit's own HMAC-authenticated events. It is not a generic connector to third-party webhooks. An explicit sender policy must authorize the subject and scope before state is written.

## Reproducible localhost example

From a checkout of the v0.3.0 code:

```sh
python -m pip install '.[http]'
export OIT_DEMO_SECRET_HEX="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python examples/http_server.py
```

Wait until the server is listening. In a second terminal with the same environment and secret, run `python examples/send_webhook.py`. Stop the server with Ctrl+C. For a single-process test that avoids shell or server startup issues, follow the [tutorial](tutorial.md). This is a local synthetic example. Do not commit or paste the secret into a public workflow. A fresh database produces applied, stale, duplicate, in that order. Use a new file via OIT_DEMO_DB for a fresh run. Never use customer data.

Endpoint: POST /consent/events. See [the signing protocol](webhooks.md). Accepted outcomes (HTTP 200): applied, duplicate, stale, redundant. A 400 denotes an invalid or unauthenticated request; 403 means a valid sender is not authorized for this event; 409 denotes conflicting identity or version; 413/415 reject oversized bodies/unsupported formats; 503 denotes unavailable authorization or storage. No identifiers are returned.

For retries after a temporary failure, retain the original event ID, version and payload; use a fresh signature and timestamp as needed. Back off and cap the retry count. Investigate 409 instead of blindly retrying. The library also offers apply_with_retry for trusted local code; it only retries SQLite BUSY/LOCKED errors, not network requests or external effects. Each attempt has its own SQLite timeout.

## Limits

Use a trusted HTTPS reverse proxy with body limits, timeouts and rate limits. Store secrets outside source control. Use a separate key and explicit authorization policy per trusted sender, not a shared key for unrelated tenants. This prototype does not implement key rotation, provider-specific signatures, database encryption, legal compliance, dispatch coordination or retention. Do not expose it to the public internet without an independent security review.
