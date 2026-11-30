from dataclasses import dataclass, asdict
from hashlib import sha256

from log_format_detector import detect_log_format, LogFormat
from syslog_parser import parse_syslog_line
from json_log_parser import parse_json_log
from log_parser import parse_log_lines
from log_normalizer import LEVEL_MAPPING
from multiline_processor import group_log_lines


@dataclass(frozen=True)
class FormatAwareLogEvent:
    event_id: str
    line_number: int
    timestamp: str | None
    level: str
    message: str
    service: str
    host: str | None
    process: str | None
    source: str
    log_format: str
    raw_log: str

    def to_dict(self) -> dict:
        return asdict(self)


def normalize_level(level: str | None) -> str:
    if not level:
        return "UNKNOWN"

    return LEVEL_MAPPING.get(level.upper(), "UNKNOWN")


def process_format_aware_logs(
    log_contents: str,
    source: str = "application",
    service: str = "unknown",
) -> list[FormatAwareLogEvent]:

    grouped_events = group_log_lines(log_contents)
    results = []

    for grouped_event in grouped_events:

        raw_log = grouped_event.raw_log
        first_line = raw_log.splitlines()[0]

        detected_format = detect_log_format(first_line)

        timestamp = None
        level = "UNKNOWN"
        message = first_line
        event_service = service
        host = None
        process = None

        if detected_format == LogFormat.JSON:

            parsed = parse_json_log(first_line)

            if parsed:
                timestamp = parsed.timestamp
                level = normalize_level(parsed.level)
                message = parsed.message
                event_service = parsed.service
                host = parsed.host

        elif detected_format == LogFormat.SYSLOG:

            parsed = parse_syslog_line(first_line)

            if parsed:
                timestamp = parsed.timestamp
                message = parsed.message
                host = parsed.hostname
                process = parsed.process

        elif detected_format == LogFormat.APPLICATION:

            parsed_entries = parse_log_lines(first_line)

            if parsed_entries:
                parsed = parsed_entries[0]
                timestamp = parsed.timestamp
                level = normalize_level(parsed.level)
                message = parsed.message

        else:
            message = first_line.strip()

        event_id = sha256(
            f"{grouped_event.line_number}:{raw_log}".encode("utf-8")
        ).hexdigest()

        event = FormatAwareLogEvent(
            event_id=event_id,
            line_number=grouped_event.line_number,
            timestamp=timestamp,
            level=level,
            message=message,
            service=event_service,
            host=host,
            process=process,
            source=source,
            log_format=detected_format.value,
            raw_log=raw_log,
        )

        results.append(event)

    return results