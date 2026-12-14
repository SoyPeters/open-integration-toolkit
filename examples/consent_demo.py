from pathlib import Path
from tempfile import TemporaryDirectory
from open_integration_toolkit import ConsentEvent, ConsentStore

with TemporaryDirectory() as folder:
    store = ConsentStore(Path(folder) / "demo.sqlite")
    grant = ConsentEvent("evt-1", "synthetic-001", "marketing-email", 1, True)
    revoke = ConsentEvent("evt-2", "synthetic-001", "marketing-email", 2, False)
    print(store.apply(revoke).value)  # applied
    print(store.apply(grant).value)  # stale
    print(store.apply(revoke).value)  # duplicate
    print(store.is_granted("synthetic-001", "marketing-email"))  # False
