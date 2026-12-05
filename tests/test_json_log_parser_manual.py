from json_log_parser import parse_json_log


test_logs = [
    """
    {
        "timestamp": "2026-11-30T10:25:01Z",
        "level": "ERROR",
        "service": "payment-service",
        "message": "Database connection failed",
        "host": "server01"
    }
    """,

    """
    {
        "@timestamp": "2026-11-30T10:26:01Z",
        "severity": "warn",
        "service_name": "storage-service",
        "msg": "Disk usage is high",
        "hostname": "server02"
    }
    """,

    """
    {
        "log_level": "critical",
        "application": "api-service",
        "event": "API unavailable"
    }
    """,
]


for log_line in test_logs:

    event = parse_json_log(log_line)

    print("=" * 70)
    print(event.to_dict() if event else "Parsing failed")

    assert event is not None


# First log
event1 = parse_json_log(test_logs[0])

assert event1.level == "ERROR"
assert event1.service == "payment-service"
assert event1.message == "Database connection failed"
assert event1.host == "server01"


# Second log
event2 = parse_json_log(test_logs[1])

assert event2.timestamp == "2026-11-30T10:26:01Z"
assert event2.level == "WARN"
assert event2.service == "storage-service"
assert event2.message == "Disk usage is high"
assert event2.host == "server02"


# Third log
event3 = parse_json_log(test_logs[2])

assert event3.level == "CRITICAL"
assert event3.service == "api-service"
assert event3.message == "API unavailable"
assert event3.timestamp is None


# Invalid JSON
assert parse_json_log("This is not JSON") is None

# JSON array is not a structured log object
assert parse_json_log("[1, 2, 3]") is None


print("\nAll JSON parser tests passed!")