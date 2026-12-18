import unittest
from pathlib import Path

from call_transcriber.config import ConfigError
from call_transcriber.transcribers import build_transcriber


class TranscribersTest(unittest.TestCase):
    def test_fake_transcriber_returns_text(self):
        transcribe = build_transcriber("fake")
        self.assertIn("a.wav", transcribe(Path("a.wav")))

    def test_unknown_transcriber_is_a_config_error(self):
        with self.assertRaises(ConfigError):
            build_transcriber("nope")