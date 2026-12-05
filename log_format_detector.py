import json
import re
from enum import Enum


class LogFormat(str, Enum):
    JSON = "json"
    SYSLOG = "syslog"
    APPLICATION = "application"
    GENERIC = "generic"


SYSLOG_PATTERN = re.compile(
    r"^(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\S+"
)

APPLICATION_PATTERN = re.compile(
    r"^\s*\[?\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"
)


def detect_log_format(log_line: str) -> LogFormat:
    """Detect the likely format of a log entry."""

    log_line = log_line.strip()

    if not log_line:
        return LogFormat.GENERIC

    # Check whether the line contains a structured JSON object.
    try:
        parsed_json = json.loads(log_line)

        if isinstance(parsed_json, dict):
            return LogFormat.JSON

    except (json.JSONDecodeError, TypeError):
        pass

    # Detect common Linux syslog format.
    if SYSLOG_PATTERN.match(log_line):
        return LogFormat.SYSLOG

    # Detect timestamp-based application logs.
    if APPLICATION_PATTERN.match(log_line):
        return LogFormat.APPLICATION

    # Fallback for unknown log formats.
    return LogFormat.GENERIC