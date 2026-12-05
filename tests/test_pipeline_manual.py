from log_pipeline import process_log_contents


sample_logs = """
2026-11-30 10:15:22 ERROR Database operation failed
Traceback (most recent call last):
  File "app.py", line 20, in connect
    db.connect()
ConnectionError: Connection refused

2026-11-30 10:16:00 INFO Application restarted
2026-11-30 10:17:00 WARN CPU usage is high
2026-11-30 10:18:00 CRIT Storage system unavailable
"""

events = process_log_contents(
    sample_logs,
    source="linux",
    service="storage-service",
)

print(f"Total processed events: {len(events)}")

for event in events:
    print("=" * 70)
    print(event.to_dict())


# Assertions
assert len(events) == 4

assert events[0].level == "ERROR"
assert events[0].line_number == 2
assert "Traceback" in events[0].raw_log
assert "ConnectionError: Connection refused" in events[0].raw_log

assert events[1].level == "INFO"
assert events[2].level == "WARNING"
assert events[3].level == "CRITICAL"

assert events[0].source == "linux"
assert events[0].service == "storage-service"

print("\nAll pipeline tests passed!")