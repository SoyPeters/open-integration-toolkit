import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from open_integration_toolkit import ConsentEvent, ConsentStore, EventConflict, Result


class ConsentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.sqlite"
        self.store = ConsentStore(self.path)

    def event(self, eid="a", version=1, granted=True, subject="demo", scope="email"):
        return ConsentEvent(eid, subject, scope, version, granted)

    def test_unknown_denied(self):
        self.assertFalse(self.store.is_granted("demo", "email"))

    def test_grant(self):
        self.assertEqual(self.store.apply(self.event()), Result.APPLIED)
        self.assertTrue(self.store.is_granted("demo", "email"))

    def test_retry(self):
        self.store.apply(self.event())
        self.assertEqual(self.store.apply(self.event()), Result.DUPLICATE)

    def test_event_id_collision(self):
        self.store.apply(self.event())
        with self.assertRaises(EventConflict):
            self.store.apply(self.event(granted=False))
        self.assertTrue(self.store.is_granted("demo", "email"))

    def test_revoke(self):
        self.store.apply(self.event())
        self.store.apply(self.event("b", 2, False))
        self.assertFalse(self.store.is_granted("demo", "email"))

    def test_late_grant_cannot_undo_revoke(self):
        self.store.apply(self.event("b", 2, False))
        self.assertEqual(self.store.apply(self.event()), Result.STALE)
        self.assertFalse(self.store.is_granted("demo", "email"))
        self.assertEqual(self.store.apply(self.event()), Result.DUPLICATE)

    def test_newer_grant(self):
        self.store.apply(self.event("b", 2, False))
        self.store.apply(self.event("c", 3, True))
        self.assertTrue(self.store.is_granted("demo", "email"))

    def test_redundant_version(self):
        self.store.apply(self.event())
        self.assertEqual(self.store.apply(self.event("b")), Result.REDUNDANT)

    def test_conflicting_version(self):
        self.store.apply(self.event())
        with self.assertRaises(EventConflict):
            self.store.apply(self.event("b", 1, False))

    def test_historical_conflicting_version(self):
        self.store.apply(self.event())
        self.store.apply(self.event("b", 2, False))
        with self.assertRaises(EventConflict):
            self.store.apply(self.event("c", 1, False))

    def test_conflict_rollback(self):
        self.store.apply(self.event())
        with self.assertRaises(EventConflict):
            self.store.apply(self.event("b", 1, False))
        self.assertEqual(self.store.apply(self.event("b", 2, False)), Result.APPLIED)

    def test_scope_isolation(self):
        self.store.apply(self.event())
        self.assertFalse(self.store.is_granted("demo", "sms"))

    def test_subject_isolation(self):
        self.store.apply(self.event())
        self.assertFalse(self.store.is_granted("other", "email"))

    def test_persistence(self):
        self.store.apply(self.event())
        self.assertTrue(ConsentStore(self.path).is_granted("demo", "email"))

    def test_concurrent_retry(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(self.store.apply, [self.event()] * 20))
        self.assertEqual(results.count(Result.APPLIED), 1)
        self.assertEqual(results.count(Result.DUPLICATE), 19)

    def test_concurrent_ordering(self):
        events = [self.event(str(i), i, i != 20) for i in range(1, 21)]
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(self.store.apply, reversed(events)))
        self.assertFalse(self.store.is_granted("demo", "email"))

    def test_invalid_fields(self):
        for kw in ({"eid": ""}, {"subject": "\ud800"}, {"subject": " demo"}, {"scope": " "}, {"version": 0},
                   {"version": True}, {"version": 2**63}, {"granted": 1}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.event(**kw)

    def test_memory_database_rejected(self):
        with self.assertRaises(ValueError):
            ConsentStore(":memory:")


if __name__ == "__main__":
    unittest.main()
