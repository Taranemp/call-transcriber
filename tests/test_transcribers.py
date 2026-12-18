import unittest
from pathlib import Path

from call_transcriber.config import ConfigError
from call_transcriber.transcribers import WhisperTranscriber, build_transcriber


class TranscribersTest(unittest.TestCase):
    def test_fake_transcriber_returns_text(self):
        transcribe = build_transcriber("fake")
        self.assertIn("a.wav", transcribe(Path("a.wav")))

    def test_unknown_transcriber_is_a_config_error(self):
        with self.assertRaises(ConfigError):
            build_transcriber("nope")

    def test_whisper_is_created_without_loading_the_model(self):
        transcribe = build_transcriber("whisper", "tiny")
        self.assertIsInstance(transcribe, WhisperTranscriber)
        self.assertEqual(transcribe.model_size, "tiny")
        self.assertIsNone(transcribe._model)  # nothing heavy happens until the first file