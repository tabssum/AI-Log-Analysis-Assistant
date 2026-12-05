from format_aware_pipeline import process_format_aware_logs
from rule_based_detector import detect_rule_based_anomalies


sample_logs = """
2026-11-30T10:30:00Z ERROR Database connection failed
2026-11-30T10:31:00Z CRITICAL Out of memory in payment service
2026-11-30T10:32:00Z WARN Connection timed out
Nov 30 10:33:00 server01 sshd[1234]: Failed password for user admin
2026-11-30T10:34:00Z ERROR No space left on device
2026-11-30T10:35:00Z INFO Application restarted successfully
"""

events = process_format_aware_logs(
    sample_logs,
    source="test-source",
    service="demo-service",
)

anomalies = detect_rule_based_anomalies(events)

print(f"Total events: {len(events)}")
print(f"Total anomalies: {len(anomalies)}")

for anomaly in anomalies:
    print("=" * 70)
    print(anomaly.to_dict())


# Expected detection categories and rules
detected_rule_ids = {anomaly.rule_id for anomaly in anomalies}

assert "ERROR_LOG_LEVEL" in detected_rule_ids
assert "CRITICAL_LOG_LEVEL" in detected_rule_ids
assert "OUT_OF_MEMORY" in detected_rule_ids
assert "CONNECTION_TIMEOUT" in detected_rule_ids
assert "AUTH_FAILURE" in detected_rule_ids
assert "DISK_FULL" in detected_rule_ids

# Verify severity
assert any(
    anomaly.severity == "CRITICAL"
    and anomaly.rule_id == "OUT_OF_MEMORY"
    for anomaly in anomalies
)

# Verify evidence
assert all(anomaly.evidence for anomaly in anomalies)

# Verify IDs
assert all(anomaly.anomaly_id for anomaly in anomalies)

print("\nAll rule-based anomaly detection tests passed!")