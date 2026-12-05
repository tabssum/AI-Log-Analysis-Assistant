from dataclasses import dataclass, asdict
from hashlib import sha256

from log_parser import ParsedLogEntry


@dataclass(frozen=True)
class NormalizedLogEvent:
    event_id: str
    line_number: int
    timestamp: str | None
    level: str
    message: str
    source: str
    service: str
    raw_log: str

    def to_dict(self) -> dict:
        return asdict(self)


# Standardize different severity names
LEVEL_MAPPING = {
    "EMERGENCY": "CRITICAL",
    "ALERT": "CRITICAL",
    "PANIC": "CRITICAL",
    "FATAL": "CRITICAL",
    "CRIT": "CRITICAL",
    "CRITICAL": "CRITICAL",
    "ERROR": "ERROR",
    "WARN": "WARNING",
    "WARNING": "WARNING",
    "NOTICE": "INFO",
    "INFO": "INFO",
    "DEBUG": "DEBUG",
    "TRACE": "DEBUG",
}


def normalize_log_entries(
    entries: list[ParsedLogEntry],
    log_contents: str,
    source: str = "application",
    service: str = "unknown",
) -> list[NormalizedLogEvent]:

    raw_lines = log_contents.splitlines()
    normalized_events = []

    for entry in entries:

        # Retrieve the original raw log line using its line number
        raw_log = raw_lines[entry.line_number - 1]

        # Normalize severity level
        normalized_level = (
            LEVEL_MAPPING.get(entry.level.upper(), "UNKNOWN")
            if entry.level
            else "UNKNOWN"
        )

        # Generate a deterministic event ID
        event_id = sha256(
            raw_log.encode("utf-8")
        ).hexdigest()

        event = NormalizedLogEvent(
            event_id=event_id,
            line_number=entry.line_number,
            timestamp=entry.timestamp,
            level=normalized_level,
            message=entry.message,
            source=source,
            service=service,
            raw_log=raw_log,
        )

        normalized_events.append(event)

    return normalized_events