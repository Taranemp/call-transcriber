from call_transcriber.config import ConfigError


def fake_transcriber(path):
    """Stand-in for Whisper: lets us test the whole service without a model."""
    return f"[fake transcript of {path.name}]"


def build_transcriber(name):
    if name == "fake":
        return fake_transcriber
    raise ConfigError(f"unknown TRANSCRIBER {name!r} (available: fake)")