import re
from dataclasses import dataclass, asdict


SYSLOG_PATTERN = re.compile(
    r"^(?P<timestamp>"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})"
    r"\s+(?P<hostname>\S+)"
    r"\s+(?P<process>[^\[:]+)"
    r"(?:\[(?P<pid>\d+)\])?"
    r":\s*(?P<message>.*)$"
)


@dataclass(frozen=True)
class SyslogEvent:
    timestamp: str
    hostname: str
    process: str
    pid: int | None
    message: str
    raw_log: str
    log_format: str = "syslog"

    def to_dict(self) -> dict:
        return asdict(self)


def parse_syslog_line(log_line: str) -> SyslogEvent | None:
    """Parse a standard Linux syslog line."""

    match = SYSLOG_PATTERN.match(log_line.strip())

    if not match:
        return None

    data = match.groupdict()

    return SyslogEvent(
        timestamp=data["timestamp"],
        hostname=data["hostname"],
        process=data["process"].strip(),
        pid=int(data["pid"]) if data["pid"] else None,
        message=data["message"],
        raw_log=log_line,
    )