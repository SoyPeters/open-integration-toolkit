# Receipts and bounded local retries

Trusted application code can inspect the result recorded for an event without changing consent.

```python
from open_integration_toolkit import ConsentEvent, ConsentStore
from open_integration_toolkit.retry import apply_with_retry

store = ConsentStore("demo.sqlite")
event = ConsentEvent("synthetic-evt-1", "synthetic-001", "email", 1, True)
result = apply_with_retry(store, event, attempts=3)
receipt = store.get_receipt(event.event_id)
assert receipt.event == event
print(receipt.result.value)
```

A receipt represents the original outcome, not current consent. It can contain potentially personal data and must not be exposed as a public endpoint or MCP tool. The store retains records without a built-in retention policy. Establish access controls and a lawful retention plan before deployment. Do not remove historical IDs casually: deleting records may weaken deduplication and conflict detection.

Retries apply only to SQLite BUSY or LOCKED errors (including extended codes). Other failures propagate. Retry attempts and backoff are bounded, but total latency also depends on SQLite's connection timeout. Do not use this helper around sending an email, charging money, or other external side effects.
