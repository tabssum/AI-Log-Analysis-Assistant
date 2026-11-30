from dataclasses import dataclass


def is_continuation_line(line: str) -> bool:
    """Identify common stack trace and indented continuation lines."""

    stripped = line.strip()

    # Indented lines are generally continuations.
    if line[:1].isspace():
        return True

    # Common Python traceback lines.
    if stripped.startswith("Traceback (most recent call last):"):
        return True

    if stripped.startswith("File "):
        return True

    if stripped.startswith("During handling of the above exception"):
        return True

    if stripped.startswith("The above exception was the direct cause"):
        return True

    # Common exception/error lines in stack traces.
    if re.match(r"^[A-Za-z_][\w.]*(?:Error|Exception):", stripped):
        return True

    return False


@dataclass(frozen=True)
class GroupedLogEvent:
    line_number: int
    raw_log: str

    def to_dict(self) -> dict:
        return {
            "line_number": self.line_number,
            "raw_log": self.raw_log,
        }


# Detect common timestamp-prefixed log entries
TIMESTAMP_START_PATTERNS = (
    r"^\s*\[?\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}",
    r"^\s*\[?\d{2,4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}",
    r"^\s*\[?\d{1,2}/[A-Za-z]{3}/\d{4}:",
    r"^\s*\[?(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}",
)


import re

TIMESTAMP_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in TIMESTAMP_START_PATTERNS
]


# Detect log entries that begin with a severity level
LEVEL_START_PATTERN = re.compile(
    r"^\s*(?:\[\s*)?"
    r"(EMERGENCY|CRITICAL|CRIT|FATAL|ERROR|WARN(?:ING)?|INFO|DEBUG|TRACE|NOTICE|ALERT|PANIC)"
    r"(?![A-Za-z0-9_])"
    r"(?:\s*\])?\s*(?:[:|\-]\s*)?",
    re.IGNORECASE,
)


def is_new_log_entry(line: str) -> bool:
    """Determine whether a line appears to start a new log event."""

    for pattern in TIMESTAMP_PATTERNS:
        if pattern.match(line):
            return True

    if LEVEL_START_PATTERN.match(line):
        return True

    return False


def group_log_lines(log_contents: str) -> list[GroupedLogEvent]:
    """Group multi-line logs into logical events."""

    grouped_events = []
    current_lines = []
    current_start_line = None

    for line_number, line in enumerate(log_contents.splitlines(), start=1):

        if not line.strip():
            continue

        if is_new_log_entry(line):

            if current_lines:
                grouped_events.append(
                    GroupedLogEvent(
                        line_number=current_start_line,
                        raw_log="\n".join(current_lines),
                    )
                )

            current_lines = [line]
            current_start_line = line_number

        elif is_continuation_line(line):

            if current_lines:
                current_lines.append(line)
            else:
                current_lines = [line]
                current_start_line = line_number

        else:

            # Unrecognized, non-indented lines are treated as standalone events.
            if current_lines:
                grouped_events.append(
                    GroupedLogEvent(
                        line_number=current_start_line,
                        raw_log="\n".join(current_lines),
                    )
                )

            current_lines = [line]
            current_start_line = line_number

    if current_lines:
        grouped_events.append(
            GroupedLogEvent(
                line_number=current_start_line,
                raw_log="\n".join(current_lines),
            )
        )

    return grouped_events
    """Group multi-line logs into logical events."""

    grouped_events = []
    current_lines = []
    current_start_line = None

    for line_number, line in enumerate(
        log_contents.splitlines(),
        start=1,
    ):

        if not line.strip():
            continue

        if is_new_log_entry(line):

            # Save the previous event
            if current_lines:
                grouped_events.append(
                    GroupedLogEvent(
                        line_number=current_start_line,
                        raw_log="\n".join(current_lines),
                    )
                )

            # Start a new event
            current_lines = [line]
            current_start_line = line_number

        else:

            # Continuation of the previous event
            if current_lines:
                current_lines.append(line)

            else:
                # Handle a file beginning with an unrecognized line
                current_lines = [line]
                current_start_line = line_number

    # Save the last event
    if current_lines:
        grouped_events.append(
            GroupedLogEvent(
                line_number=current_start_line,
                raw_log="\n".join(current_lines),
            )
        )

    return grouped_events