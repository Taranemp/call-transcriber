import re
from dataclasses import dataclass
from datetime import datetime

# Expected name: out-09121234567-20261209-143015.wav
_PATTERN = re.compile(
    r"out-(?P<phone>0\d{10})-(?P<date>\d{8})-(?P<time>\d{6})\.(?:wav|mp3)",
    re.IGNORECASE,
)


class InvalidFilenameError(ValueError):
    """Raised when a recording file name does not match the expected pattern."""


@dataclass(frozen=True)
class CallInfo:
    phone_number: str
    timestamp: datetime


def parse_filename(name):
    match = _PATTERN.fullmatch(name)
    if not match:
        raise InvalidFilenameError(f"unexpected file name: {name!r}")

    try:
        timestamp = datetime.strptime(match["date"] + match["time"], "%Y%m%d%H%M%S")
    except ValueError as exc:
        raise InvalidFilenameError(f"invalid date or time in: {name!r}") from exc

    return CallInfo(phone_number=match["phone"], timestamp=timestamp)