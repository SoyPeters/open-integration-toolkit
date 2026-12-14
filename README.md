# Open Integration Toolkit

**Early prototype (v0.3.0)** · [PyPI](https://pypi.org/project/open-integration-toolkit/) · [Documentation](https://soypeters.github.io/open-integration-toolkit/) · [Español](docs/README.es.md)

Small Python building blocks for reliable integration workflows. The initial module stores versioned consent events in SQLite so duplicate deliveries and out-of-order events do not silently overwrite newer consent decisions.

## What it does

- Applies state changes and records event IDs in one SQLite transaction.
- Rejects reused event IDs with different payloads and conflicting versions.
- Records stale events without replacing newer state.
- Denies unknown consent by default, independently for each subject and scope.
- Uses Python's standard library for the core modules.
- Verifies a custom HMAC-signed consent webhook format before storing events. See [the webhook protocol](docs/webhooks.md).

- Offers an optional, local read-only MCP consent checker. See [MCP setup](docs/mcp.md).
- Includes an optional [HTTP adapter](docs/http.md), [event receipts and bounded local retries](docs/receipts.md), and [automation integration patterns](docs/automation.md).

## Quick start

Python 3.11 or newer. Install the published version from PyPI:

```sh
python -m pip install open-integration-toolkit==0.3.0
# Optional local MCP adapter:
python -m pip install 'open-integration-toolkit[mcp]==0.3.0'
# Optional HTTP adapter:
python -m pip install 'open-integration-toolkit[http]==0.3.0'
```

For development, clone this repository and run:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m unittest discover -s tests -v
python examples/consent_demo.py
# Optional integration tests:
python -m pip install '.[mcp,http]' httpx
python -m unittest discover -s tests -v
```

Windows PowerShell activation: `.venv\Scripts\Activate.ps1`.

```python
from open_integration_toolkit import ConsentEvent, ConsentStore

store = ConsentStore("consent.sqlite")
store.apply(ConsentEvent("evt-2", "synthetic-001", "email", 2, False))
store.apply(ConsentEvent("evt-1", "synthetic-001", "email", 1, True))
assert not store.is_granted("synthetic-001", "email")
```

The second event is stale. `apply()` returns `APPLIED`, `DUPLICATE`, `STALE`, or `REDUNDANT`; conflicting data raises `EventConflict`.

## Integration contract and limitations

The caller must authenticate events, assign globally unique event IDs, and obtain a trustworthy, monotonically increasing version for each subject/scope from one authoritative source. Do not use local arrival order as event version. Multiple unsynchronized sources need an upstream ordering policy. Use opaque subject IDs; these can still be personal data if linkable.

The optional webhook module verifies only the toolkit's custom signature protocol, not third-party provider formats. The prototype does not send messages, manage identity, synchronize external CRM systems, enforce legal compliance, encrypt records, or implement retention/deletion policies. A permission read and a subsequent external send are not an atomic operation: a withdrawal can occur between them. Production systems need a separate dispatch coordination strategy, access controls, a retention policy, backups, and security review. If reads fail, callers must stop dispatch rather than assume consent. The database is a local file; this is not a distributed service. An event log grows until a future retention strategy is designed. No real customer data should be used in examples or public reports.

## Status and roadmap

The initial implementation was developed with AI assistance for Christopher Peters. It is an early prototype with automated tests and synthetic examples. Adoption and downstream impact have not yet been established. No production deployments are claimed. See [ROADMAP.md](ROADMAP.md) for planned work and [CONTRIBUTING.md](CONTRIBUTING.md) for ways to help.

## Try it and share feedback

Follow the [15-minute synthetic HTTP tutorial](docs/tutorial.md). Report reproducible defects using [Issues](https://github.com/SoyPeters/open-integration-toolkit/issues/new/choose), or discuss real integration constraints in [Discussions](https://github.com/SoyPeters/open-integration-toolkit/discussions). Do not share customer data or credentials.

## Distribution

Version 0.3.0 was published to [PyPI](https://pypi.org/project/open-integration-toolkit/0.3.0/) via [GitHub Actions Trusted Publishing](https://github.com/SoyPeters/open-integration-toolkit/actions/runs/49356229865), with provenance attestations for the wheel and source distribution. Maintainers can follow [the release guide](docs/release.md) for future releases.

## License

MIT. See [LICENSE](LICENSE).
