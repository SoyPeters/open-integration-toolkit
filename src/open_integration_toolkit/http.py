"""Optional FastAPI adapter for the toolkit's own signed webhook format."""
from collections.abc import Callable
import sqlite3

from .consent import ConsentEvent, ConsentStore, EventConflict
from .webhook import MAX_BODY_BYTES, WebhookError, verify_event


def create_app(store: ConsentStore, *, secret: bytes,
               authorize: Callable[[ConsentEvent], bool]):
    """Create a single trusted-sender endpoint with an explicit policy.

    The caller owns the secret, authorization policy, transport security,
    rate limits and deployment. No read endpoint or sending tool is exposed.
    """
    from fastapi import FastAPI, HTTPException, Request
    from starlette.concurrency import run_in_threadpool
    from starlette.requests import ClientDisconnect

    if type(secret) is not bytes or len(secret) < 32:
        raise ValueError("secret must be at least 32 bytes")
    if not callable(authorize):
        raise TypeError("an explicit sender authorization policy is required")

    app = FastAPI(title="Open Integration Toolkit", docs_url=None,
                  redoc_url=None, openapi_url=None)

    @app.post("/consent/events")
    async def receive(request: Request):
        def single_header(name: str) -> str:
            values = request.headers.getlist(name)
            if len(values) != 1:
                raise HTTPException(400, "Invalid webhook")
            return values[0]

        timestamp = single_header("x-oit-timestamp")
        signature = single_header("x-oit-signature")
        content_type = single_header("content-type")
        if content_type.split(";", 1)[0].strip().lower() != "application/json":
            raise HTTPException(415, "Unsupported content type")
        encodings = request.headers.getlist("content-encoding")
        if encodings and (len(encodings) != 1 or encodings[0].lower() != "identity"):
            raise HTTPException(415, "Unsupported content encoding")

        body = bytearray()
        try:
            async for chunk in request.stream():
                if len(body) + len(chunk) > MAX_BODY_BYTES:
                    raise HTTPException(413, "Webhook too large")
                body.extend(chunk)
        except ClientDisconnect:
            raise HTTPException(400, "Invalid webhook") from None
        try:
            event = verify_event(bytes(body), timestamp=timestamp,
                                 signature=signature, secret=secret)
        except WebhookError:
            raise HTTPException(400, "Invalid webhook") from None
        # Fail closed if the policy denies or throws. No state is written.
        try:
            allowed = await run_in_threadpool(authorize, event)
        except Exception:
            raise HTTPException(503, "Authorization unavailable") from None
        if allowed is not True:
            raise HTTPException(403, "Event not authorized")
        try:
            result = await run_in_threadpool(store.apply, event)
        except EventConflict:
            raise HTTPException(409, "Event conflict") from None
        except sqlite3.Error:
            raise HTTPException(503, "Storage unavailable") from None
        # Every accepted result is committed; never return event identifiers.
        return {"result": result.value}

    return app
