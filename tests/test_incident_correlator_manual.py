from rule_based_detector import detect_rule_based_anomalies
from statistical_detector import detect_error_spikes
from incident_correlator import correlate_anomalies
from format_aware_pipeline import process_format_aware_logs


raw_logs = [
    # Payment service: anomalies within 5 minutes
    '{"timestamp":"2026-11-30T10:00:00","level":"ERROR","service":"payment-service","message":"Connection timed out"}',
    '{"timestamp":"2026-11-30T10:01:00","level":"ERROR","service":"payment-service","message":"Service unavailable"}',
    '{"timestamp":"2026-11-30T10:02:00","level":"CRITICAL","service":"payment-service","message":"Out of memory"}',

    # Another service: separate incident
    '{"timestamp":"2026-11-30T10:10:00","level":"ERROR","service":"auth-service","message":"Failed password authentication"}',
]


# Step 1: Ingest logs
log_contents = "\n".join(raw_logs)

events = process_format_aware_logs(log_contents)
# Step 2: Rule-based detection
rule_anomalies = detect_rule_based_anomalies(events)

print(f"Rule-based anomalies: {len(rule_anomalies)}")


# Step 3: Statistical detection
statistical_anomalies = detect_error_spikes(
    events,
    bucket_minutes=1,
    baseline_buckets=2,
    minimum_spike=3,
)

print(f"Statistical anomalies: {len(statistical_anomalies)}")


# Step 4: Combine anomalies from both detectors
all_anomalies = rule_anomalies + statistical_anomalies

print(f"Total anomalies: {len(all_anomalies)}")


# Step 5: Correlate anomalies
incidents = correlate_anomalies(
    all_anomalies,
    correlation_window_minutes=5,
)


# Step 6: Display incidents
print("\nCorrelated Incidents:")

for incident in incidents:
    print(incident.to_dict())


# Step 7: Validate
assert len(incidents) >= 1

payment_incident = next(
    incident
    for incident in incidents
    if incident.service == "payment-service"
)

assert payment_incident.anomaly_count >= 2

print("\nTEST PASSED: Incident correlation successful!")