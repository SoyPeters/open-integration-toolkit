import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from open_integration_toolkit import ConsentEvent, ConsentStore, EventConflict, Result
from open_integration_toolkit.retry import apply_with_retry


def database_error(code):
    error = sqlite3.OperationalError("synthetic database failure")
    error.sqlite_errorcode = code
    return error


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = ConsentStore(Path(folder.name) / "test.sqlite")
        self.event = ConsentEvent("e1", "demo", "email", 1, True)

    def test_unknown_receipt(self):
        self.assertIsNone(self.store.get_receipt("missing"))

    def test_original_outcome_survives_retry(self):
        self.store.apply(self.event)
        self.store.apply(ConsentEvent("e2", "demo", "email", 2, False))
        self.assertEqual(self.store.apply(self.event), Result.DUPLICATE)
        receipt = self.store.get_receipt("e1")
        self.assertEqual(receipt.event, self.event)
        self.assertEqual(receipt.result, Result.APPLIED)
        self.assertFalse(self.store.is_granted("demo", "email"))

    def test_stale_receipt(self):
        self.store.apply(ConsentEvent("e2", "demo", "email", 2, False))
        self.store.apply(self.event)
        self.assertEqual(self.store.get_receipt("e1").result, Result.STALE)

    def test_conflicting_event_has_no_receipt(self):
        self.store.apply(self.event)
        with self.assertRaises(EventConflict):
            self.store.apply(ConsentEvent("e3", "demo", "email", 1, False))
        self.assertIsNone(self.store.get_receipt("e3"))


class RetryTests(unittest.TestCase):
    def setUp(self):
        self.store = Mock(spec=ConsentStore)
        self.event = ConsentEvent("e1", "demo", "email", 1, True)

    @patch("open_integration_toolkit.retry.time.sleep")
    def test_busy_then_success(self, sleep):
        self.store.apply.side_effect = [database_error(sqlite3.SQLITE_BUSY),
                                        database_error(sqlite3.SQLITE_LOCKED),
                                        Result.APPLIED]
        self.assertEqual(apply_with_retry(self.store, self.event), Result.APPLIED)
        self.assertEqual(self.store.apply.call_count, 3)
        for call in self.store.apply.call_args_list:
            self.assertEqual(call.args, (self.event,))
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [0.05, 0.1])

    @patch("open_integration_toolkit.retry.time.sleep")
    def test_extended_busy_code(self, sleep):
        self.store.apply.side_effect = [database_error(sqlite3.SQLITE_BUSY | (2 << 8)),
                                        Result.DUPLICATE]
        self.assertEqual(apply_with_retry(self.store, self.event), Result.DUPLICATE)
        sleep.assert_called_once()

    @patch("open_integration_toolkit.retry.time.sleep")
    def test_exhausted(self, sleep):
        self.store.apply.side_effect = database_error(sqlite3.SQLITE_BUSY)
        with self.assertRaises(sqlite3.OperationalError):
            apply_with_retry(self.store, self.event, attempts=2)
        self.assertEqual(self.store.apply.call_count, 2)
        sleep.assert_called_once()

    @patch("open_integration_toolkit.retry.time.sleep")
    def test_other_errors_not_retried(self, sleep):
        for error in (database_error(sqlite3.SQLITE_IOERR),
                      sqlite3.OperationalError("unknown code"),
                      EventConflict("conflict")):
            with self.subTest(error=error):
                self.store.reset_mock()
                self.store.apply.side_effect = error
                with self.assertRaises(type(error)):
                    apply_with_retry(self.store, self.event)
                self.store.apply.assert_called_once()
        sleep.assert_not_called()

    def test_invalid_settings(self):
        for options in ({"attempts": 0}, {"attempts": True}, {"attempts": 6},
                        {"initial_delay": float("nan")}, {"initial_delay": -1},
                        {"initial_delay": 2}, {"initial_delay": True}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                apply_with_retry(self.store, self.event, **options)
        self.store.apply.assert_not_called()
