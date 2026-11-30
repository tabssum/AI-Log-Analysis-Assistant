from dataclasses import dataclass, asdict
import re


@dataclass(frozen=True)
class LogAnomaly:
    anomaly_id: str
    event_id: str
    rule_id: str
    category: str
    severity: str
    description: str
    evidence: str
    timestamp: str | None
    service: str
    host: str | None
    source: str
    log_format: str

    def to_dict(self) -> dict:
        return asdict(self)


RULES = [
    {
        "rule_id": "AUTH_FAILURE",
        "category": "security",
        "severity": "HIGH",
        "description": "Authentication failure detected",
        "patterns": [
            r"failed password",
            r"authentication failed",
            r"login failed",
            r"invalid credentials",
        ],
    },
    {
        "rule_id": "DISK_FULL",
        "category": "resource",
        "severity": "HIGH",
        "description": "Disk space exhaustion detected",
        "patterns": [
            r"no space left on device",
            r"disk full",
            r"filesystem full",
        ],
    },
    {
        "rule_id": "SERVICE_UNAVAILABLE",
        "category": "availability",
        "severity": "HIGH",
        "description": "Service availability failure detected",
        "patterns": [
            r"service unavailable",
            r"server unavailable",
            r"connection refused",
        ],
    },
    {
        "rule_id": "OUT_OF_MEMORY",
        "category": "resource",
        "severity": "CRITICAL",
        "description": "Out-of-memory condition detected",
        "patterns": [
            r"out of memory",
            r"\boom\b",
            r"memory exhausted",
        ],
    },
    {
        "rule_id": "SEGMENTATION_FAULT",
        "category": "application",
        "severity": "CRITICAL",
        "description": "Segmentation fault detected",
        "patterns": [
            r"segmentation fault",
            r"\bsegfault\b",
        ],
    },
    {
        "rule_id": "CONNECTION_TIMEOUT",
        "category": "network",
        "severity": "MEDIUM",
        "description": "Connection timeout detected",
        "patterns": [
            r"connection timed out",
            r"connect timeout",
            r"request timeout",
        ],
    },
]


def detect_rule_based_anomalies(events) -> list[LogAnomaly]:

    anomalies = []

    for event in events:

        message = event.message or ""
        raw_log = event.raw_log or ""

        searchable_text = f"{message}\n{raw_log}".lower()

        # Severity-based detection
        if event.level == "CRITICAL":

            anomalies.append(
                LogAnomaly(
                    anomaly_id=f"{event.event_id}:CRITICAL_LEVEL",
                    event_id=event.event_id,
                    rule_id="CRITICAL_LOG_LEVEL",
                    category="severity",
                    severity="CRITICAL",
                    description="Critical log event detected",
                    evidence=message,
                    timestamp=event.timestamp,
                    service=event.service,
                    host=event.host,
                    source=event.source,
                    log_format=event.log_format,
                )
            )

        elif event.level == "ERROR":

            anomalies.append(
                LogAnomaly(
                    anomaly_id=f"{event.event_id}:ERROR_LEVEL",
                    event_id=event.event_id,
                    rule_id="ERROR_LOG_LEVEL",
                    category="severity",
                    severity="HIGH",
                    description="Error log event detected",
                    evidence=message,
                    timestamp=event.timestamp,
                    service=event.service,
                    host=event.host,
                    source=event.source,
                    log_format=event.log_format,
                )
            )

        # Pattern-based detection
        for rule in RULES:

            matched_pattern = None

            for pattern in rule["patterns"]:

                if re.search(pattern, searchable_text, re.IGNORECASE):
                    matched_pattern = pattern
                    break

            if matched_pattern:

                anomalies.append(
                    LogAnomaly(
                        anomaly_id=f"{event.event_id}:{rule['rule_id']}",
                        event_id=event.event_id,
                        rule_id=rule["rule_id"],
                        category=rule["category"],
                        severity=rule["severity"],
                        description=rule["description"],
                        evidence=message,
                        timestamp=event.timestamp,
                        service=event.service,
                        host=event.host,
                        source=event.source,
                        log_format=event.log_format,
                    )
                )

    return anomalies