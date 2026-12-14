import hashlib
import hmac
import importlib.util
import json
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from open_integration_toolkit import ConsentStore
from open_integration_toolkit.http import create_app

HAS_HTTP = all(importlib.util.find_spec(name) is not None for name in ("fastapi", "httpx"))
KEY = b"synthetic-fixture-key-not-for-use!!"


@unittest.skipUnless(HAS_HTTP, "install the HTTP extra and httpx")
class HTTPTests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = ConsentStore(Path(folder.name) / "test.sqlite")
        self.authorize = lambda event: event.subject == "demo" and event.scope == "email"
        self.client = TestClient(create_app(self.store, secret=KEY, authorize=self.authorize))
        self.addCleanup(self.client.close)

    def payload(self, **overrides):
        data = dict(event_id="e1", subject="demo", scope="email", version=1, granted=True)
        data.update(overrides)
        return json.dumps(data).encode()

    def headers(self, body, timestamp=None):
        ts = str(int(time.time())) if timestamp is None else timestamp
        digest = hmac.new(KEY, b"v1." + ts.encode() + b"." + body, hashlib.sha256).hexdigest()
        return {"content-type": "application/json", "x-oit-timestamp": ts,
                "x-oit-signature": digest}

    def send(self, body=None, headers=None):
        if body is None:
            body = self.payload()
        if headers is None:
            headers = self.headers(body)
        return self.client.post("/consent/events", content=body, headers=headers)

    def test_apply_retry_revoke_and_stale(self):
        self.assertEqual(self.send().json(), {"result": "applied"})
        self.assertEqual(self.send().json(), {"result": "duplicate"})
        revoke = self.payload(event_id="e3", version=3, granted=False)
        self.assertEqual(self.send(revoke).json(), {"result": "applied"})
        stale = self.payload(event_id="e2", version=2)
        self.assertEqual(self.send(stale).json(), {"result": "stale"})
        self.assertFalse(self.store.is_granted("demo", "email"))

    def test_bad_signature(self):
        body = self.payload()
        headers = self.headers(body)
        headers["x-oit-signature"] = "0" * 64
        self.assertEqual(self.send(body, headers).status_code, 400)
        self.assertIsNone(self.store.get_receipt("e1"))

    def test_expired(self):
        body = self.payload()
        self.assertEqual(self.send(body, self.headers(body, str(int(time.time()) - 600))).status_code, 400)

    def test_duplicate_headers(self):
        body = self.payload()
        headers = list(self.headers(body).items())
        headers.append(("x-oit-signature", "0" * 64))
        self.assertEqual(self.send(body, headers).status_code, 400)

    def test_missing_header(self):
        body = self.payload()
        headers = self.headers(body)
        del headers["x-oit-timestamp"]
        self.assertEqual(self.send(body, headers).status_code, 400)

    def test_content_type(self):
        body = self.payload()
        headers = self.headers(body)
        headers["content-type"] = "text/plain"
        self.assertEqual(self.send(body, headers).status_code, 415)

    def test_content_encoding(self):
        body = self.payload()
        headers = self.headers(body)
        headers["content-encoding"] = "gzip"
        self.assertEqual(self.send(body, headers).status_code, 415)

    def test_too_large(self):
        self.assertEqual(self.send(b"x" * 16385).status_code, 413)

    def test_sender_authorization(self):
        self.assertEqual(self.send(self.payload(subject="other")).status_code, 403)
        self.assertEqual(self.send(self.payload(scope="sms")).status_code, 403)
        self.assertIsNone(self.store.get_receipt("e1"))

    def test_conflict(self):
        self.assertEqual(self.send().status_code, 200)
        self.assertEqual(self.send(self.payload(granted=False)).status_code, 409)
        self.assertTrue(self.store.is_granted("demo", "email"))

    def test_storage_failure(self):
        with patch.object(self.store, "apply", side_effect=sqlite3.OperationalError("private detail")):
            response = self.send()
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private detail", response.text)
        self.assertIsNone(self.store.get_receipt("e1"))

    def test_policy_failure(self):
        from fastapi.testclient import TestClient
        def broken_policy(event):
            raise RuntimeError("private detail")
        with TestClient(create_app(self.store, secret=KEY, authorize=broken_policy)) as client:
            body = self.payload()
            response = client.post("/consent/events", content=body, headers=self.headers(body))
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private detail", response.text)
        self.assertIsNone(self.store.get_receipt("e1"))

    def test_config_validation(self):
        with self.assertRaises(ValueError):
            create_app(self.store, secret=b"short", authorize=self.authorize)
        with self.assertRaises(TypeError):
            create_app(self.store, secret=KEY, authorize=None)
