"""Synthetic localhost demo. Not a production deployment."""
import os
from open_integration_toolkit import ConsentStore
from open_integration_toolkit.http import create_app


def main():
    import uvicorn
    secret = bytes.fromhex(os.environ["OIT_DEMO_SECRET_HEX"])
    store = ConsentStore(os.environ.get("OIT_DEMO_DB", "demo.sqlite"))
    app = create_app(store, secret=secret,
                     authorize=lambda event: event.subject == "synthetic-001"
                     and event.scope == "email")
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False)


if __name__ == "__main__":
    main()
