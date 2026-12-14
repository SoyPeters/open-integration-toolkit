# Roadmap

- v0.1: transactional consent storage, duplicate and version conflict handling.
- v0.2: custom signed webhook protocol and local read-only MCP adapter. Published to PyPI and independently smoke-tested.
- v0.3 (published): optional HTTP adapter, event receipts, bounded local retries, integration examples and dependency audits.
- Documentation website and Discussions are enabled. Independent adoption is not yet established.
- Next: gather independent feedback before adding more database backends or deployment options. Define retention and deletion behavior without weakening deduplication. Investigate a dispatch/outbox contract only with a concrete use case.
- Defer PostgreSQL, Docker distribution and broader MCP access until requirements and security boundaries are justified.

Adoption evidence: record genuine independent feedback, downstream references and meaningful merged external contributions as they arise. Do not manufacture engagement or downloads. All current public examples are synthetic.
