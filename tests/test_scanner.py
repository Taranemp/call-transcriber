import os
import tempfile
import time
import unittest
from pathlib import Path

from call_transcriber.scanner import find_ready_files


class FindReadyFilesTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.folder = Path(self._tmp.name)

    def make_file(self, name, age_seconds=60):
        path = self.folder / name
        path.write_bytes(b"x")
        old = time.time() - age_seconds
        os.utime(path, (old, old))  # pretend the file was last changed age_seconds ago
        return path

    def test_returns_old_audio_files_sorted_by_name(self):
        b = self.make_file("b.wav")
        a = self.make_file("a.mp3")
        self.assertEqual(find_ready_files(self.folder, min_age_seconds=5), [a, b])

    def test_ignores_non_audio_files(self):
        self.make_file("notes.txt")
        self.assertEqual(find_ready_files(self.folder, min_age_seconds=5), [])

    def test_ignores_files_still_being_written(self):
        self.make_file("new.wav", age_seconds=0)
        self.assertEqual(find_ready_files(self.folder, min_age_seconds=5), [])

    def test_ignores_folders_named_like_audio(self):
        (self.folder / "sub.wav").mkdir()
        self.assertEqual(find_ready_files(self.folder, min_age_seconds=5), [])