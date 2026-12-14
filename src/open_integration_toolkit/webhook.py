"""Authenticate toolkit-specific consent webhook payloads before storage.

This is a custom protocol, not a verifier for third-party provider signatures.
"""
import hashlib
import hmac
import json
import re
import time

from .consent import ConsentEvent, ConsentStore, Result

MAX_BODY_BYTES = 16_384
_FIELDS = {"event_id", "subject", "scope", "version", "granted"}


class WebhookError(ValueError):
    """A webhook failed authentication or payload validation."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("nonstandard JSON constant")


def verify_event(body: bytes, *, timestamp: str, signature: str,
                 secret: bytes, max_skew_seconds: int = 300,
                 now: int | None = None) -> ConsentEvent:
    """Verify HMAC-SHA256 over b'v1.' + timestamp + b'.' + the raw body.

    Timestamp: canonical positive Unix seconds. Signature: 64 lowercase
    hexadecimal characters. A shared secret must contain at least 32 bytes.
    Both past and future timestamps outside the tolerance are rejected.
    Use the real clock in production; 'now' is for deterministic tests.
    """
    if type(secret) is not bytes or len(secret) < 32:
        raise ValueError("secret must be at least 32 bytes")
    if type(max_skew_seconds) is not int or not 1 <= max_skew_seconds <= 3600:
        raise ValueError("max_skew_seconds must be between 1 and 3600")
    if now is not None and (type(now) is not int or now < 0):
        raise ValueError("now must be nonnegative integer Unix seconds")
    if type(body) is not bytes or not 1 <= len(body) <= MAX_BODY_BYTES:
        raise WebhookError("invalid body size or type")
    if not isinstance(timestamp, str) or re.fullmatch(r"[1-9][0-9]{0,11}", timestamp) is None:
        raise WebhookError("invalid timestamp")
    if not isinstance(signature, str) or re.fullmatch(r"[0-9a-f]{64}", signature) is None:
        raise WebhookError("invalid signature")
    current = int(time.time()) if now is None else now
    if abs(current - int(timestamp)) > max_skew_seconds:
        raise WebhookError("timestamp outside allowed window")
    expected = hmac.new(secret, b"v1." + timestamp.encode("ascii") + b"." + body,
                        hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise WebhookError("invalid signature")
    try:
        data = json.loads(body.decode("utf-8"), object_pairs_hook=_unique_object,
                          parse_constant=_reject_constant)
        if not isinstance(data, dict) or set(data) != _FIELDS:
            raise ValueError("unexpected fields")
        return ConsentEvent(**data)
    except (ValueError, TypeError, RecursionError) as exc:
        raise WebhookError("invalid consent payload") from exc


def apply_webhook(store: ConsentStore, body: bytes, *, timestamp: str,
                  signature: str, secret: bytes, max_skew_seconds: int = 300,
                  now: int | None = None) -> Result:
    """Verify and validate before writing. Storage errors propagate."""
    event = verify_event(body, timestamp=timestamp, signature=signature,
                         secret=secret, max_skew_seconds=max_skew_seconds, now=now)
    return store.apply(event)
