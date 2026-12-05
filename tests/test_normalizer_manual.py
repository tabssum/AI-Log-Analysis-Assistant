from log_parser import parse_log_lines
from log_normalizer import normalize_log_entries


sample_logs = """
2026-11-30 10:15:22 ERROR Database connection failed
2026-11-30 10:15:23 WARN CPU usage is high
2026-11-30 10:15:24 CRIT Disk failure detected
[INFO] Application started
"""


entries = parse_log_lines(sample_logs)

events = normalize_log_entries(
    entries,
    sample_logs,
    source="linux",
    service="storage-service",
)

for event in events:
    print(event.to_dict())