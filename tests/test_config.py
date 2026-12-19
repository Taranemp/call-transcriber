import unittest
from pathlib import Path

from call_transcriber.config import Config, ConfigError


class ConfigTest(unittest.TestCase):
    def test_defaults(self):
        config = Config.from_env({"API_URL": "http://x/hook"})
        self.assertEqual(config.api_url, "http://x/hook")
        self.assertEqual(config.watch_dir, Path("data/incoming"))
        self.assertEqual(config.state_db, Path("data/state.db"))
        self.assertEqual(config.poll_interval, 30.0)
        self.assertEqual(config.min_file_age, 5.0)
        self.assertEqual(config.transcriber, "whisper")        
        self.assertEqual(config.whisper_model, "small")

    def test_overrides(self):
        config = Config.from_env({
            "API_URL": "http://x/hook",
            "WATCH_DIR": "/calls",
            "POLL_INTERVAL": "10",
            "TRANSCRIBER": "whisper",
        })
        self.assertEqual(config.watch_dir, Path("/calls"))
        self.assertEqual(config.poll_interval, 10.0)
        self.assertEqual(config.transcriber, "whisper")

    def test_api_url_is_required(self):
        with self.assertRaises(ConfigError):
            Config.from_env({})

    def test_number_must_be_valid(self):
        for bad in ("abc", "0", "-5"):
            with self.subTest(value=bad):
                with self.assertRaises(ConfigError):
                    Config.from_env({"API_URL": "http://x", "POLL_INTERVAL": bad})