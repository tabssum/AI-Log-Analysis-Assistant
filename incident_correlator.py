from dataclasses import dataclass, asdict
from datetime import datetime, timedelta


@dataclass
class Incident:
    incident_id: str
    service: str
    severity: str
    title: str
    start_time: str
    end_time: str
    anomaly_count: int
    anomalies: list

    def to_dict(self):
        return asdict(self)


SEVERITY_PRIORITY = {
    "LOW": 1,
    "MEDIUM": 2,
    "WARNING": 2,
    "HIGH": 3,
    "CRITICAL": 4,
}


def get_anomaly_dict(anomaly):
    if hasattr(anomaly, "to_dict"):
        return anomaly.to_dict()

    if isinstance(anomaly, dict):
        return anomaly

    raise TypeError("Unsupported anomaly format")


def parse_anomaly_timestamp(anomaly_data):

    timestamp = (
        anomaly_data.get("timestamp")
        or anomaly_data.get("time_bucket")
    )

    if not timestamp:
        return None

    try:
        return datetime.fromisoformat(
            timestamp.replace("Z", "+00:00")
        )
    except ValueError:
        return None


def get_anomaly_service(anomaly_data):
    return anomaly_data.get("service") or "unknown"


def get_anomaly_severity(anomaly_data):
    return anomaly_data.get("severity", "LOW").upper()


def correlate_anomalies(
    anomalies,
    correlation_window_minutes=5,
):
    if correlation_window_minutes <= 0:
        raise ValueError(
            "correlation_window_minutes must be greater than zero"
        )

    # Convert anomalies into a common representation.
    records = []

    for anomaly in anomalies:

        anomaly_data = get_anomaly_dict(anomaly)
        timestamp = parse_anomaly_timestamp(anomaly_data)

        if timestamp is None:
            continue

        records.append({
            "data": anomaly_data,
            "timestamp": timestamp,
            "service": get_anomaly_service(anomaly_data),
            "severity": get_anomaly_severity(anomaly_data),
        })

    # Sort anomalies chronologically.
    records.sort(key=lambda record: record["timestamp"])

    # Group anomalies by service.
    service_groups = {}

    for record in records:
        service_groups.setdefault(
            record["service"], []
        ).append(record)

    incidents = []
    incident_number = 1

    window = timedelta(
        minutes=correlation_window_minutes
    )

    # Correlate anomalies within each service.
    for service, service_records in service_groups.items():

        current_group = []

        for record in service_records:

            if not current_group:
                current_group.append(record)
                continue

            previous_timestamp = current_group[-1]["timestamp"]

            # Start a new incident if the time gap is too large.
            if record["timestamp"] - previous_timestamp > window:

                incidents.append(
                    build_incident(
                        current_group,
                        incident_number,
                    )
                )

                incident_number += 1
                current_group = [record]

            else:
                current_group.append(record)

        # Process the final group.
        if current_group:

            incidents.append(
                build_incident(
                    current_group,
                    incident_number,
                )
            )

            incident_number += 1

    return incidents


def build_incident(records, incident_number):

    anomalies = [
        record["data"]
        for record in records
    ]

    service = records[0]["service"]

    highest_severity = max(
        (record["severity"] for record in records),
        key=lambda severity: SEVERITY_PRIORITY.get(
            severity, 0
        ),
    )

    start_time = records[0]["timestamp"]
    end_time = records[-1]["timestamp"]

    incident_id = f"INC-{incident_number:04d}"

    title = (
        f"{service} incident: "
        f"{len(records)} anomalies detected"
    )

    return Incident(
        incident_id=incident_id,
        service=service,
        severity=highest_severity,
        title=title,
        start_time=start_time.isoformat(),
        end_time=end_time.isoformat(),
        anomaly_count=len(anomalies),
        anomalies=anomalies,
    )