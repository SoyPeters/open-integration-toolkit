"""Send synthetic events to the local example, without logging secrets."""
import hashlib
import hmac
import json
import os
import time
from urllib.request import Request, urlopen


def send(event_id, version, granted):
    body = json.dumps(dict(event_id=event_id, subject="synthetic-001",
                           scope="email", version=version, granted=granted)).encode()
    ts = str(int(time.time()))
    secret = bytes.fromhex(os.environ["OIT_DEMO_SECRET_HEX"])
    signature = hmac.new(secret, b"v1." + ts.encode("ascii") + b"." + body,
                         hashlib.sha256).hexdigest()
    request = Request("http://127.0.0.1:8000/consent/events", data=body,
                      headers={"Content-Type": "application/json",
                               "X-OIT-Timestamp": ts, "X-OIT-Signature": signature})
    with urlopen(request, timeout=30) as response:
        print(response.read().decode())


if __name__ == "__main__":
    send("revoke-v2", 2, False)
    send("grant-v1", 1, True)
    send("revoke-v2", 2, False)
