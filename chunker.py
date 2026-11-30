from dataclasses import dataclass
import re

from log_parser import ParsedLogEntry


@dataclass(frozen=True)
class LogChunk:
    chunk_index: int
    entries: tuple[ParsedLogEntry, ...]
    error_line_numbers: tuple[int, ...]
    service: str = "unknown"

    @property
    def start_line_number(self) -> int:
        return self.entries[0].line_number

    @property
    def end_line_number(self) -> int:
        return self.entries[-1].line_number

    @property
    def text(self) -> str:
        lines = []
        for entry in self.entries:
            fields = []
            if entry.timestamp is not None:
                fields.append(entry.timestamp)
            if entry.level is not None:
                fields.append(entry.level)
            fields.append(entry.message)
            lines.append(" ".join(fields))
        return "\n".join(lines)


def infer_service(entry: ParsedLogEntry) -> str:
    """Infer service name from the beginning of a log message."""

    message = entry.message.strip()

    match = re.match(
        r"^([A-Za-z0-9_-]+-service)\b",
        message,
        re.IGNORECASE,
    )

    if match:
        return match.group(1).lower()

    return "unknown"


def create_event_chunks(
    entries: list[ParsedLogEntry],
    context_entries: int = 3,
) -> list[LogChunk]:
    """Create context chunks around errors without mixing services."""

    if context_entries < 0:
        raise ValueError("context_entries must be zero or greater")

    # Group entries by inferred service.
    service_groups = {}

    for index, entry in enumerate(entries):
        service = infer_service(entry)

        service_groups.setdefault(
            service,
            [],
        ).append((index, entry))

    chunks: list[LogChunk] = []

    # Process each service independently.
    for service, service_entries in service_groups.items():

        error_indices = [
            index
            for index, (_, entry) in enumerate(service_entries)
            if entry.level in {"ERROR", "CRITICAL"}
        ]

        if not error_indices:
            continue

        windows = [
            (
                max(0, error_index - context_entries),
                min(
                    len(service_entries) - 1,
                    error_index + context_entries,
                ),
                service_entries[error_index][1].line_number,
            )
            for error_index in error_indices
        ]

        start_index, end_index, error_line = windows[0]
        error_line_numbers = [error_line]

        service_chunks = []

        for next_start, next_end, next_error_line in windows[1:]:

            if next_start <= end_index + 1:

                end_index = max(end_index, next_end)
                error_line_numbers.append(next_error_line)

                continue

            service_chunks.append(
                (
                    start_index,
                    end_index,
                    error_line_numbers,
                )
            )

            start_index = next_start
            end_index = next_end
            error_line_numbers = [next_error_line]

        service_chunks.append(
            (
                start_index,
                end_index,
                error_line_numbers,
            )
        )

        # Convert service-specific windows into LogChunk objects.
        for start_index, end_index, error_lines in service_chunks:

            chunk_entries = tuple(
                entry
                for _, entry in service_entries[
                    start_index : end_index + 1
                ]
            )

            chunks.append(
                LogChunk(
                    chunk_index=len(chunks) + 1,
                    entries=chunk_entries,
                    error_line_numbers=tuple(error_lines),
                    service=service,
                )
            )

    return chunks