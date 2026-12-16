import time
from pathlib import Path

AUDIO_SUFFIXES = {".wav", ".mp3"}


def find_ready_files(folder, min_age_seconds=5):
    """Return audio files in `folder` not modified for at least `min_age_seconds`."""
    now = time.time()
    ready = []
    for path in Path(folder).iterdir():
        if not path.is_file():
            continue
        if path.suffix.lower() not in AUDIO_SUFFIXES:
            continue
        if now - path.stat().st_mtime < min_age_seconds:
            continue
        ready.append(path)
    return sorted(ready)