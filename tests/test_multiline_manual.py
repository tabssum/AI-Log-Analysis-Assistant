from multiline_processor import group_log_lines


sample_logs = """
2026-11-30 10:15:22 ERROR Database operation failed
Traceback (most recent call last):
  File "app.py", line 20, in connect
    db.connect()
ConnectionError: Connection refused

2026-11-30 10:16:00 INFO Application restarted
2026-11-30 10:17:00 WARN CPU usage is high
"""

events = group_log_lines(sample_logs)

print(f"Total grouped events: {len(events)}")

for event in events:
    print("=" * 60)
    print(event.to_dict())

assert len(events) == 3, f"Expected 3 events, got {len(events)}"

assert "Traceback (most recent call last):" in events[0].raw_log
assert "ConnectionError: Connection refused" in events[0].raw_log

assert events[0].line_number == 2
assert events[1].raw_log == "2026-11-30 10:16:00 INFO Application restarted"

print("All multiline tests passed!")