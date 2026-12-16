import unittest
from datetime import datetime

from call_transcriber.filename import InvalidFilenameError, parse_filename


class ParseFilenameTest(unittest.TestCase):
    def test_valid_wav(self):
        info = parse_filename("out-09121234567-20261209-143015.wav")
        self.assertEqual(info.phone_number, "09121234567")
        self.assertEqual(info.timestamp, datetime(2026, 12, 9, 14, 30, 15))

    def test_valid_mp3(self):
        info = parse_filename("out-09121234567-20261209-143015.mp3")
        self.assertEqual(info.phone_number, "09121234567")
        self.assertEqual(info.timestamp, datetime(2026, 12, 9, 14, 30, 15))

    def test_invalid_names_raise(self):
        bad_names = [
            "in-09121234567-20261209-143015.wav",   # wrong prefix
            "out-0912123-20261209-143015.wav",      # phone too short
            "out-09121234567-20261309-143015.wav",  # month 13
            "out-09121234567-20261209-256100.wav",  # hour 25
            "out-09121234567-20261209-143015.txt",  # wrong extension
            "out-09121234567-20261209-143015",      # no extension
        ]
        for name in bad_names:
            with self.subTest(name=name):
                with self.assertRaises(InvalidFilenameError):
                    parse_filename(name)