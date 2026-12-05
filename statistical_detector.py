from dataclasses import dataclass, asdict
from datetime import datetime
from statistics import mean, stdev


@dataclass(frozen=True)
class StatisticalAnomaly:
    anomaly_id: str
    service: str
    time_bucket: str
    observed_count: int
    baseline_mean: float
    baseline_std: float
    threshold: float
    z_score: float
    severity: str
    description: str

    def to_dict(self) -> dict:
        return asdict(self)


def parse_timestamp(timestamp: str | None):
    if not timestamp:
        return None

    try:
        return datetime.fromisoformat(
            timestamp.replace("Z", "+00:00")
        )
    except ValueError:
        return None


def detect_error_spikes(
    events,
    bucket_minutes: int = 1,
    baseline_buckets: int = 5,
    z_threshold: float = 3.0,
    minimum_spike: int = 3,
) -> list[StatisticalAnomaly]:

    if bucket_minutes <= 0:
        raise ValueError("bucket_minutes must be greater than zero")

    if baseline_buckets < 2:
        raise ValueError("baseline_buckets must be at least 2")

    # Collect timestamped ERROR and CRITICAL events.
    service_buckets = {}

    for event in events:

        if event.level not in {"ERROR", "CRITICAL"}:
            continue

        timestamp = parse_timestamp(event.timestamp)

        if timestamp is None:
            continue

        # Align timestamps to the configured bucket interval.
        minute = (timestamp.minute // bucket_minutes) * bucket_minutes

        bucket_time = timestamp.replace(
            minute=minute,
            second=0,
            microsecond=0,
        )

        service = event.service or "unknown"

        service_buckets.setdefault(service, {})

        bucket_key = bucket_time.isoformat()

        service_buckets[service][bucket_key] = (
            service_buckets[service].get(bucket_key, 0) + 1
        )

    anomalies = []

    for service, buckets in service_buckets.items():

        sorted_buckets = sorted(buckets.items())

        for index, (current_bucket, current_count) in enumerate(
            sorted_buckets
        ):

            # We need sufficient historical buckets.
            if index < baseline_buckets:
                continue

            historical_counts = [
                count
                for _, count in sorted_buckets[
                    index - baseline_buckets:index
                ]
            ]

            baseline_mean = mean(historical_counts)
            baseline_std = stdev(historical_counts)

            # Avoid division by zero when historical counts are constant.
            if baseline_std == 0:

                threshold = baseline_mean + minimum_spike
                z_score = (
                    float("inf")
                    if current_count > baseline_mean
                    else 0.0
                )

            else:

                threshold = (
                    baseline_mean + z_threshold * baseline_std
                )

                z_score = (
                    current_count - baseline_mean
                ) / baseline_std

            # Detect only significant increases.
            if (
                current_count > threshold
                and current_count >= baseline_mean + minimum_spike
            ):

                severity = (
                    "CRITICAL"
                    if current_count >= baseline_mean + 10
                    else "HIGH"
                )

                anomaly = StatisticalAnomaly(
                    anomaly_id=(
                        f"{service}:{current_bucket}:ERROR_SPIKE"
                    ),
                    service=service,
                    time_bucket=current_bucket,
                    observed_count=current_count,
                    baseline_mean=round(baseline_mean, 2),
                    baseline_std=round(baseline_std, 2),
                    threshold=round(threshold, 2),
                    z_score=(
                        z_score
                        if z_score == float("inf")
                        else round(z_score, 2)
                    ),
                    severity=severity,
                    description=(
                        f"Error spike detected for {service}: "
                        f"{current_count} error events compared "
                        f"with baseline mean {baseline_mean:.2f}"
                    ),
                )

                anomalies.append(anomaly)

    return anomalies