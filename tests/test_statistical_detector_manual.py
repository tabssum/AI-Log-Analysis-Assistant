from format_aware_pipeline import process_format_aware_logs
from statistical_detector import detect_error_spikes


# Simulate normal error activity followed by a sudden spike.
raw_logs = [
    # Baseline: 1 error per minute for 5 minutes
    '{"timestamp":"2026-11-30T10:00:00","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:01:00","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:02:00","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:03:00","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:04:00","level":"ERROR","service":"payment-service","message":"Payment error"}',

    # Spike: 8 errors within the next minute
    '{"timestamp":"2026-11-30T10:05:00","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:05:05","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:05:10","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:05:15","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:05:20","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:05:25","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:05:30","level":"ERROR","service":"payment-service","message":"Payment error"}',
    '{"timestamp":"2026-11-30T10:05:35","level":"ERROR","service":"payment-service","message":"Payment error"}',
]


# Step 1: Convert raw logs into structured events.
log_contents = "\n".join(raw_logs)

events = process_format_aware_logs(log_contents)

print(f"Total events processed: {len(events)}")

print("\nExtracted events:")
for event in events:
    print(event.to_dict())


# Step 2: Run statistical anomaly detection.
anomalies = detect_error_spikes(
    events,
    bucket_minutes=1,
    baseline_buckets=5,
    z_threshold=3.0,
    minimum_spike=3,
)


# Step 3: Display results.
print("\nStatistical Anomalies:")

for anomaly in anomalies:
    print(anomaly.to_dict())


# Step 4: Basic validation.
assert len(anomalies) >= 1, "Expected an error spike to be detected"

assert anomalies[0].service == "payment-service"

assert anomalies[0].observed_count == 8

print("\nTEST PASSED: Error spike successfully detected!")