from hashlib import sha256

from log_parser import parse_log_lines
from log_normalizer import NormalizedLogEvent, LEVEL_MAPPING
from multiline_processor import group_log_lines


def process_log_contents(
    log_contents: str,
    source: str = "application",
    service: str = "unknown",
) -> list[NormalizedLogEvent]:
    """
    Process raw log contents through grouping, parsing and normalization.
    """

    grouped_events = group_log_lines(log_contents)
    normalized_events = []

    for grouped_event in grouped_events:

        # Extract the first line of the grouped event.
        first_line = grouped_event.raw_log.splitlines()[0]

        # Parse timestamp, severity and message from the first line.
        parsed_entries = parse_log_lines(first_line)

        if not parsed_entries:
            continue

        parsed_entry = parsed_entries[0]

        # Normalize the log severity.
        normalized_level = (
            LEVEL_MAPPING.get(parsed_entry.level.upper(), "UNKNOWN")
            if parsed_entry.level
            else "UNKNOWN"
        )

        # Generate a unique event ID using line number and full log content.
        event_id = sha256(
            f"{grouped_event.line_number}:{grouped_event.raw_log}".encode("utf-8")
        ).hexdigest()

        # Build the structured event.
        event = NormalizedLogEvent(
            event_id=event_id,
            line_number=grouped_event.line_number,
            timestamp=parsed_entry.timestamp,
            level=normalized_level,
            message=parsed_entry.message,
            source=source,
            service=service,
            raw_log=grouped_event.raw_log,
        )

        normalized_events.append(event)

    return normalized_events