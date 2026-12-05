import json
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class JSONLogEvent:
    timestamp: str | None
    level: str
    service: str
    message: str
    host: str | None
    raw_log: str
    log_format: str = "json"

    def to_dict(self) -> dict:
        return asdict(self)


def parse_json_log(log_line: str) -> JSONLogEvent | None:
    """Parse a structured JSON log entry."""

    try:
        data = json.loads(log_line)
    except (json.JSONDecodeError, TypeError):
        return None

    if not isinstance(data, dict):
        return None

    timestamp = data.get("timestamp") or data.get("@timestamp")

    level = (
        data.get("level")
        or data.get("severity")
        or data.get("log_level")
        or "UNKNOWN"
    )

    service = (
        data.get("service")
        or data.get("service_name")
        or data.get("application")
        or "unknown"
    )

    message = (
        data.get("message")
        or data.get("msg")
        or data.get("event")
        or ""
    )

    host = data.get("host") or data.get("hostname")

    return JSONLogEvent(
        timestamp=str(timestamp) if timestamp is not None else None,
        level=str(level).upper(),
        service=str(service),
        message=str(message),
        host=str(host) if host is not None else None,
        raw_log=log_line,
    )