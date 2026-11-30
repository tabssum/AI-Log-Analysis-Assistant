from format_aware_pipeline import process_format_aware_logs


sample_logs = """
{"timestamp":"2026-11-30T10:25:01Z","level":"ERROR","service":"payment-service","message":"Database connection failed","host":"server01"}
Nov 30 10:26:01 server02 cron: Job executed successfully
2026-11-30T10:27:01Z WARN CPU usage is high
Something unexpected happened in the system
"""

events = process_format_aware_logs(
    sample_logs,
    source="test-source",
)

print(f"Total events: {len(events)}")

for event in events:
    print("=" * 70)
    print(event.to_dict())


assert len(events) == 4

# JSON
assert events[0].log_format == "json"
assert events[0].level == "ERROR"
assert events[0].service == "payment-service"
assert events[0].host == "server01"
assert events[0].message == "Database connection failed"

# Syslog
assert events[1].log_format == "syslog"
assert events[1].host == "server02"
assert events[1].process == "cron"
assert events[1].message == "Job executed successfully"

# Application
assert events[2].log_format == "application"
assert events[2].level == "WARNING"
assert events[2].message == "CPU usage is high"

# Generic
assert events[3].log_format == "generic"
assert events[3].level == "UNKNOWN"
assert events[3].message == "Something unexpected happened in the system"

# Common metadata
assert all(event.event_id for event in events)
assert all(event.raw_log for event in events)
assert all(event.source == "test-source" for event in events)

print("\nAll format-aware pipeline tests passed!")