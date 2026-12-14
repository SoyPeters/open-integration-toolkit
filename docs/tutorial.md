# A reproducible consent webhook test

This tutorial tests an in-process FastAPI app using the published v0.3.0 package. It uses a temporary SQLite database, a random ephemeral key, and synthetic identifiers. It does not contact any external service or start a network server.

## Setup

Create a fresh Python 3.11+ virtual environment, activate it, and install:

```sh
python -m pip install 'open-integration-toolkit[http]==0.3.0' httpx
```

Save the following as demo.py and run python demo.py:

```python
import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from open_integration_toolkit import ConsentStore
from open_integration_toolkit.http import create_app

key = secrets.token_bytes(32)

def send(client, event_id, version, granted, subject="demo"):
    body = json.dumps(dict(event_id=event_id, subject=subject,
                           scope="email", version=version,
                           granted=granted)).encode("utf-8")
    ts = str(int(time.time()))
    sig = hmac.new(key, b"v1." + ts.encode("ascii") + b"." + body,
                   hashlib.sha256).hexdigest()
    return client.post("/consent/events", content=body,
                       headers={"content-type": "application/json",
                                "x-oit-timestamp": ts, "x-oit-signature": sig})

with TemporaryDirectory() as folder:
    store = ConsentStore(Path(folder) / "demo.sqlite")
    app = create_app(store, secret=key, authorize=lambda e:
                     e.subject == "demo" and e.scope == "email")
    with TestClient(app) as client:
        for args, expected in [
            (("withdrawal", 2, False), "applied"),
            (("old-grant", 1, True), "stale"),
            (("withdrawal", 2, False), "duplicate"),
        ]:
            reply = send(client, *args)
            assert reply.status_code == 200
            assert reply.json()["result"] == expected
            print(expected)
        assert send(client, "other", 3, True, "unauthorized").status_code == 403
        assert send(client, "withdrawal", 2, True).status_code == 409
    assert not store.is_granted("demo", "email")
    print("consent denied; authorization and conflict checks passed")
```

The output should contain applied, stale, duplicate and the final confirmation. The earlier grant cannot override the withdrawal; an unauthorized subject is denied, and a reused event ID with conflicting data is rejected.

This demonstrates recorded state only, not permission to dispatch a real message. In deployment, verify provider signatures separately, use an authoritative version source, protect credentials, enforce access controls and define retention and dispatch coordination.

## Feedback

Try it and tell us which parts are useful, confusing or unsuitable for your actual workflow. [Open a discussion](https://github.com/SoyPeters/open-integration-toolkit/discussions) for use cases or [report a reproducible issue](https://github.com/SoyPeters/open-integration-toolkit/issues/new/choose) for defects. No secrets or personal data, please.

## Español

El tutorial anterior prueba el adaptador FastAPI sin abrir un servidor de red, con una base SQLite temporal, una clave aleatoria y datos ficticios. Instala el paquete indicado, guarda el código como demo.py y ejecuta python demo.py.

El resultado esperado es applied (revocación registrada), stale (permiso antiguo descartado) y duplicate (reintento detectado). Las comprobaciones restantes verifican el rechazo de un sujeto no autorizado (403) y un conflicto de ID (409). La autorización final permanece denegada.

Comparte comentarios sobre casos reales sin publicar datos privados. Este ejemplo no implementa envío de mensajes, autenticación del proveedor externo ni cumplimiento normativo.
