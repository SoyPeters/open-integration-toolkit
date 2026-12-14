import hashlib
import hmac
import json
import tempfile
import unittest
from pathlib import Path

from open_integration_toolkit import ConsentStore, Result, EventConflict
from open_integration_toolkit.webhook import WebhookError, apply_webhook, verify_event

# Synthetic fixture only, not a deployment secret.
KEY = b"test-only-key-not-for-production!!"
NOW = 1700000000


def encode(**overrides):
    data = dict(event_id="e1", subject="synthetic", scope="email",
                version=1, granted=True)
    data.update(overrides)
    return json.dumps(data).encode()


def sign(body, timestamp=str(NOW), key=KEY):
    return hmac.new(key, b"v1." + timestamp.encode() + b"." + body,
                    hashlib.sha256).hexdigest()


class WebhookTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = ConsentStore(Path(temp.name) / "db.sqlite")

    def deliver(self, body=None, timestamp=str(NOW), signature=None, secret=KEY):
        body = encode() if body is None else body
        signature = sign(body, timestamp) if signature is None else signature
        return apply_webhook(self.store, body, timestamp=timestamp,
                             signature=signature, secret=secret, now=NOW)

    def test_valid(self):
        self.assertEqual(self.deliver(), Result.APPLIED)
        self.assertTrue(self.store.is_granted("synthetic", "email"))

    def test_repeat(self):
        self.deliver()
        self.assertEqual(self.deliver(), Result.DUPLICATE)

    def test_tampered_body(self):
        with self.assertRaises(WebhookError):
            self.deliver(encode(granted=False), signature=sign(encode()))
        self.assertFalse(self.store.is_granted("synthetic", "email"))
        self.assertEqual(self.deliver(), Result.APPLIED)

    def test_wrong_secret(self):
        with self.assertRaises(WebhookError):
            self.deliver(secret=b"x" * 32)
        self.assertFalse(self.store.is_granted("synthetic", "email"))

    def test_expired(self):
        with self.assertRaises(WebhookError):
            self.deliver(timestamp=str(NOW - 301))

    def test_future(self):
        with self.assertRaises(WebhookError):
            self.deliver(timestamp=str(NOW + 301))

    def test_boundary(self):
        self.assertEqual(self.deliver(timestamp=str(NOW - 300)), Result.APPLIED)

    def test_changed_timestamp(self):
        with self.assertRaises(WebhookError):
            self.deliver(timestamp=str(NOW + 1), signature=sign(encode()))

    def test_invalid_timestamps(self):
        for ts in ("0", "01", "-1", "1.0", " 1", "1e9", "1234567890123"):
            with self.subTest(ts=ts), self.assertRaises(WebhookError):
                self.deliver(timestamp=ts)

    def test_invalid_signature_format(self):
        for sig in ("", "0" * 63, "G" * 64, "A" * 64):
            with self.subTest(sig=sig), self.assertRaises(WebhookError):
                self.deliver(signature=sig)

    def test_invalid_json(self):
        for body in (b"not json", b"[]", b"null", b"\xff", b'{"version":NaN}',
                     b'{"granted":true,"granted":false}', b"[" * 1200 + b"]" * 1200):
            with self.subTest(body=body[:40]), self.assertRaises(WebhookError):
                self.deliver(body)

    def test_invalid_schema(self):
        for body in (encode(extra=1), encode(version=True), encode(granted=1),
                     encode(scope=" "), encode(subject="\ud800"), b'{"event_id":"e1"}'):
            with self.subTest(body=body), self.assertRaises(WebhookError):
                self.deliver(body)

    def test_oversized_body(self):
        with self.assertRaises(WebhookError):
            self.deliver(b"x" * 16385)

    def test_short_key(self):
        with self.assertRaises(ValueError):
            self.deliver(secret=b"short")

    def test_invalid_skew_config(self):
        for skew in (0, True, 3601):
            with self.subTest(skew=skew), self.assertRaises(ValueError):
                verify_event(encode(), timestamp=str(NOW), signature=sign(encode()),
                             secret=KEY, now=NOW, max_skew_seconds=skew)

    def test_stale_grant(self):
        self.deliver(encode(event_id="e2", version=2, granted=False))
        self.assertEqual(self.deliver(), Result.STALE)
        self.assertFalse(self.store.is_granted("synthetic", "email"))

    def test_conflicting_event(self):
        self.deliver()
        with self.assertRaises(EventConflict):
            self.deliver(encode(granted=False))
        self.assertTrue(self.store.is_granted("synthetic", "email"))


if __name__ == "__main__":
    unittest.main()
