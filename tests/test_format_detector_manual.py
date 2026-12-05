from log_format_detector import detect_log_format, LogFormat


test_logs = [
    (
        '{"timestamp":"2026-11-30T10:25:01Z",'
        '"level":"ERROR","message":"Database failed"}',
        LogFormat.JSON,
    ),
    (
        "Nov 30 10:25:01 server01 sshd[1234]: Failed password",
        LogFormat.SYSLOG,
    ),
    (
        "2026-11-30T10:25:01Z ERROR Payment service unavailable",
        LogFormat.APPLICATION,
    ),
    (
        "Something unexpected happened in the system",
        LogFormat.GENERIC,
    ),
]


for log_line, expected_format in test_logs:

    detected_format = detect_log_format(log_line)

    print(f"Log: {log_line}")
    print(f"Expected: {expected_format.value}")
    print(f"Detected: {detected_format.value}")
    print("-" * 60)

    assert detected_format == expected_format


print("All format detection tests passed!")