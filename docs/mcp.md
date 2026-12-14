# Experimental read-only MCP adapter

This optional adapter uses the official MCP Python SDK v2. The base consent and webhook library remains dependency-free at runtime.

Install from a checkout:

```sh
python -m pip install '.[mcp]'
python -m unittest discover -s tests -v
```

Create a synthetic consent database (never use real customer identifiers for a demo):

```python
from open_integration_toolkit import ConsentEvent, ConsentStore

store = ConsentStore("demo.sqlite")
store.apply(ConsentEvent("example-1", "synthetic-001", "email", 1, True))
```

Configure a local MCP host that supports stdio with the following example, replacing the absolute Python and database paths. Use the Python executable from the environment where the optional extra is installed.

```json
{
  "mcpServers": {
    "oit-consent-demo": {
      "command": "/absolute/path/to/.venv/bin/python",
      "args": ["-m", "open_integration_toolkit.mcp_server"],
      "env": {
        "OIT_CONSENT_DB": "/absolute/path/to/demo.sqlite",
        "OIT_SUBJECT": "synthetic-001",
        "OIT_SCOPE": "email"
      }
    }
  }
}
```

The single tool, check_consent, accepts no arguments. It reports granted and available as boolean fields. Unknown consent returns granted=false, available=true. Database failure returns granted=false, available=false. A host must treat an error, missing result, or unavailable state as no authorization.

The administrator selects one subject/scope per server instance; the agent cannot change that pair or the database path. The adapter opens the existing file in read-only mode and does not create a missing file. Never point it at an untrusted database. Use operating-system access controls and a trusted local host. This configuration does not provide remote authentication, a multitenant authorization boundary, or an atomic dispatch permission. Do not expose it as a remote network service. The model must not treat a positive answer as permission to send a message; a separate dispatch-time mechanism remains necessary.

SDK documentation: https://py.sdk.modelcontextprotocol.io/
