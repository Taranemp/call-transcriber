import os
from dataclasses import dataclass
from pathlib import Path


class ConfigError(Exception):
    """The service was started with missing or invalid settings."""


@dataclass(frozen=True)
class Config:
    api_url: str
    watch_dir: Path = Path("data/incoming")
    state_db: Path = Path("data/state.db")
    poll_interval: float = 30.0
    min_file_age: float = 5.0
    transcriber: str = "whisper"    
    whisper_model: str = "small"

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        api_url = env.get("API_URL")
        if not api_url:
            raise ConfigError("API_URL is required (where to POST the results)")
        return cls(
            api_url=api_url,
            watch_dir=Path(env.get("WATCH_DIR", "data/incoming")),
            state_db=Path(env.get("STATE_DB", "data/state.db")),
            poll_interval=_positive_number(env, "POLL_INTERVAL", 30.0),
            min_file_age=_positive_number(env, "MIN_FILE_AGE", 5.0),
            transcriber=env.get("TRANSCRIBER", "whisper"),            
            whisper_model=env.get("WHISPER_MODEL", "small"),
        )


def _positive_number(env, key, default):
    raw = env.get(key)
    if raw is None:
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ConfigError(f"{key} must be a number, got {raw!r}") from None
    if value <= 0:
        raise ConfigError(f"{key} must be greater than 0, got {raw!r}")
    return value