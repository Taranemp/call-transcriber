import tempfile
import unittest
from pathlib import Path

from call_transcriber.store import ProcessedStore


class ProcessedStoreTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db_path = Path(tmp.name) / "state.db"

    def open_store(self):
        store = ProcessedStore(self.db_path)
        # cleanups run in reverse order, so the DB is closed before the folder is deleted
        # (Windows refuses to delete a file that is still open)
        self.addCleanup(store.close)
        return store

    def test_new_file_has_no_status(self):
        self.assertIsNone(self.open_store().status("a.wav"))

    def test_mark_done(self):
        store = self.open_store()
        store.mark_done("a.wav")
        self.assertEqual(store.status("a.wav"), "done")

    def test_mark_failed(self):
        store = self.open_store()
        store.mark_failed("a.wav", "corrupt file")
        self.assertEqual(store.status("a.wav"), "failed")

    def test_state_survives_restart(self):
        first = self.open_store()
        first.mark_done("a.wav")
        first.close()

        second = self.open_store()
        self.assertEqual(second.status("a.wav"), "done")