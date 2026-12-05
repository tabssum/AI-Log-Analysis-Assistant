from syslog_parser import parse_syslog_line


test_logs = [
    "Nov 30 10:25:01 server01 sshd[1234]: Failed password for user admin",
    "Nov 30 10:26:15 server02 cron: Job executed successfully",
    "Dec  1 09:10:20 web01 nginx[987]: HTTP request failed",
]


for log_line in test_logs:

    event = parse_syslog_line(log_line)

    print("=" * 70)
    print(event.to_dict() if event else "Parsing failed")

    assert event is not None
    assert event.hostname
    assert event.process
    assert event.message


# PID extraction
assert parse_syslog_line(test_logs[0]).pid == 1234

# Process without PID
assert parse_syslog_line(test_logs[1]).pid is None

# Hostname validation
assert parse_syslog_line(test_logs[0]).hostname == "server01"

# Message validation
assert parse_syslog_line(test_logs[0]).message == (
    "Failed password for user admin"
)

# Invalid format
assert parse_syslog_line("This is not a syslog entry") is None

print("\nAll Syslog parser tests passed!")