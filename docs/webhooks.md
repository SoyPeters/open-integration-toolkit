# Signed consent webhooks (experimental)

This module defines a small custom protocol for systems you control. It does not implement Kajabi, Stripe, Meta, or any other provider's signature scheme.

Sender and receiver share a randomly generated secret of at least 32 bytes (generate via Python's secrets.token_bytes(32), store outside source control). Use a separate secret per trusted sender and endpoint; the receiver must authorize that sender for the events it can produce.

Send a UTF-8 JSON object with exactly these fields:

```json
{"event_id":"synthetic-e1","subject":"synthetic-001","scope":"email","version":1,"granted":true}
```

The sender computes a lowercase hexadecimal HMAC-SHA256 using the secret over the exact bytes of the ASCII string v1., the canonical Unix timestamp in seconds, a period, and the raw body. Pass the timestamp and signature as separate headers, e.g. X-OIT-Timestamp and X-OIT-Signature. The receiver must reject missing or duplicate headers and pass the original body bytes, not reserialized JSON.

```python
import hashlib
import hmac
import json
import os
import time
from open_integration_toolkit import ConsentStore
from open_integration_toolkit.webhook import apply_webhook

# Both trusted parties obtain this same secret from a secure configuration.
secret = bytes.fromhex(os.environ["OIT_WEBHOOK_SECRET_HEX"])
body = json.dumps(dict(event_id="e1", subject="synthetic", scope="email",
                       version=1, granted=True)).encode("utf-8")
timestamp = str(int(time.time()))
signature = hmac.new(secret, b"v1." + timestamp.encode("ascii") + b"." + body,
                     hashlib.sha256).hexdigest()
store = ConsentStore("consent.sqlite")
result = apply_webhook(store, body, timestamp=timestamp,
                       signature=signature, secret=secret)
```

Use HTTPS, enforce an HTTP body-size limit before buffering, and synchronize clocks. The verifier accepts at most 16 KiB and defaults to a five-minute clock tolerance in both directions. Retrying after expiration requires a fresh signature and timestamp but the same event ID and payload. The store deduplicates authenticated events; a valid signature alone does not prevent replay within the clock window. Never log raw payloads or secrets. Return a generic rejection for WebhookError, handle EventConflict as a conflict requiring investigation, and treat storage failures as retryable failures rather than accepting an uncommitted event.

The library is not an HTTP server and does not implement rate limits, key rotation, sender authorization, dispatch coordination, encryption, or retention. See the main README for additional production limitations.
