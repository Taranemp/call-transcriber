import logging

from call_transcriber.config import ConfigError

log = logging.getLogger(__name__)


def fake_transcriber(path):
    """Stand-in for Whisper: lets us test the whole service without a model."""
    return f"[fake transcript of {path.name}]"


class WhisperTranscriber:
    """Persian speech-to-text with faster-whisper. The model loads on first use."""

    def __init__(self, model_size="small", language="fa"):
        self.model_size = model_size
        self.language = language
        self._model = None

    def __call__(self, path):
        if self._model is None:
            # imported here so the tests and the fake mode do not need faster-whisper
            from faster_whisper import WhisperModel

            log.info("loading Whisper model %r (the first run downloads it)", self.model_size)
            self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
        segments, _info = self._model.transcribe(str(path), language=self.language)
        return " ".join(segment.text.strip() for segment in segments).strip()


def build_transcriber(name, whisper_model="small"):
    if name == "fake":
        return fake_transcriber
    if name == "whisper":
        return WhisperTranscriber(whisper_model)
    raise ConfigError(f"unknown TRANSCRIBER {name!r} (available: fake, whisper)")