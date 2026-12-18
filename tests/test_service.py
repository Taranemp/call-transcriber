import os
import tempfile
import time
import unittest
from pathlib import Path

from call_transcriber.api_client import ApiError
from call_transcriber.service import process_file, scan_once
from call_transcriber.store import ProcessedStore

FILE_A = "out-09121234567-20261209-143015.wav"
FILE_B = "out-09127654321-20261209-143100.wav"


class FakeClient:
    """Raises the given errors one by one, then succeeds. Remembers what it sent."""

    def __init__(self, errors=()):
        self.errors = list(errors)
        self.sent = []
        self.calls = 0

    def send(self, payload):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        self.sent.append(payload)


class ProcessFileTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = ProcessedStore(Path(tmp.name) / "state.db")
        self.addCleanup(self.store.close)
        self.sleeps = []

    def run_process(self, name=FILE_A, client=None, transcriber=None, max_attempts=3):
        client = client if client is not None else FakeClient()
        transcriber = transcriber or (lambda path: "salam")
        result = process_file(
            Path(name), transcriber, client, self.store,
            max_attempts=max_attempts, backoff=1.0, sleep=self.sleeps.append,
        )
        return result, client

    def test_success(self):
        result, client = self.run_process()
        self.assertEqual(result, "done")
        self.assertEqual(self.store.status(FILE_A), "done")
        self.assertEqual(client.sent, [{
            "file_name": FILE_A,
            "phone_number": "09121234567",
            "timestamp": "2026-12-09T14:30:15",
            "text": "salam",
        }])

    def test_invalid_file_name_is_failed_and_not_sent(self):
        result, client = self.run_process(name="bad.wav")
        self.assertEqual(result, "failed")
        self.assertEqual(self.store.status("bad.wav"), "failed")
        self.assertEqual(client.sent, [])

    def test_transcription_error_is_failed_and_not_sent(self):
        def broken(path):
            raise RuntimeError("corrupt audio")

        result, client = self.run_process(transcriber=broken)
        self.assertEqual(result, "failed")
        self.assertEqual(self.store.status(FILE_A), "failed")
        self.assertEqual(client.sent, [])

    def test_temporary_api_error_is_retried(self):
        client = FakeClient([ApiError("HTTP 503", retryable=True)])
        result, client = self.run_process(client=client)
        self.assertEqual(result, "done")
        self.assertEqual(client.calls, 2)
        self.assertEqual(self.sleeps, [1.0])

    def test_permanent_api_error_is_not_retried(self):
        client = FakeClient([ApiError("HTTP 400", retryable=False)])
        result, client = self.run_process(client=client)
        self.assertEqual(result, "failed")
        self.assertEqual(client.calls, 1)
        self.assertEqual(self.sleeps, [])

    def test_gives_up_for_now_but_does_not_mark_the_file(self):
        client = FakeClient([ApiError("HTTP 503", retryable=True)] * 5)
        result, client = self.run_process(client=client, max_attempts=3)
        self.assertEqual(result, "retry_later")
        self.assertEqual(client.calls, 3)
        self.assertEqual(self.sleeps, [1.0, 2.0])
        self.assertIsNone(self.store.status(FILE_A))


class ScanOnceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "calls"
        self.folder.mkdir()
        self.store = ProcessedStore(Path(tmp.name) / "state.db")
        self.addCleanup(self.store.close)

    def make_file(self, name):
        path = self.folder / name
        path.write_bytes(b"x")
        old = time.time() - 60
        os.utime(path, (old, old))  # pretend it was finished a minute ago
        return path

    def scan(self, client):
        return scan_once(
            self.folder, lambda path: "salam", client, self.store,
            min_age_seconds=5, sleep=lambda s: None,
        )

    def test_skips_files_that_are_already_handled(self):
        self.make_file(FILE_A)
        self.make_file(FILE_B)
        self.store.mark_done(FILE_A)
        client = FakeClient()
        results = self.scan(client)
        self.assertEqual(results, {"done": 1, "failed": 0, "retry_later": 0})
        self.assertEqual([p["file_name"] for p in client.sent], [FILE_B])

    def test_unexpected_error_in_one_file_does_not_stop_the_others(self):
        self.make_file(FILE_A)
        self.make_file(FILE_B)
        client = FakeClient([RuntimeError("bug")])  # first file blows up
        results = self.scan(client)
        self.assertEqual(results, {"done": 1, "failed": 1, "retry_later": 0})
        self.assertEqual(self.store.status(FILE_A), "failed")
        self.assertEqual(self.store.status(FILE_B), "done")