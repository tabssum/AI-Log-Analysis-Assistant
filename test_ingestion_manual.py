from log_pipeline import process_log_contents


sample_logs = """
2026-11-30 10:20:00 ERROR Database connection failed
2026-11-30T10:21:00Z WARN CPU usage is high
ERROR Disk failure detected
This is a random log entry
2026-11-30 10:22:00 INFO Application restarted
"""

events = process_log_contents(
    sample_logs,
    source="linux",
    service="storage-service",
)

print(f"Total events: {len(events)}")

for event in events:
    print("=" * 60)
    print(event.to_dict())


# Basic validation
assert len(events) == 5, f"Expected 5 events, got {len(events)}"

assert events[0].level == "ERROR"
assert events[1].level == "WARNING"
assert events[2].level == "ERROR"
assert events[3].message == "This is a random log entry"
assert events[4].level == "INFO"

print("\nAll ingestion tests passed!")