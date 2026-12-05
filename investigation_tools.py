
from typing import Any


def get_field(record: Any, *field_names: str, default=None):
    """Read a field from either a dictionary or an object."""

    for field in field_names:
        if isinstance(record, dict):
            value = record.get(field)
        else:
            value = getattr(record, field, None)

        if value is not None:
            return value

    return default


def search_logs(
    logs: list[Any],
    service: str | None = None,
    severity: str | None = None,
    limit: int = 20,
) -> list[Any]:

    if limit <= 0:
        raise ValueError("limit must be greater than zero")

    results = []

    for log in logs:
        log_service = get_field(log, "service")
        log_severity = str(
            get_field(log, "severity", "level", default="")
        ).upper()

        if service and log_service != service:
            continue

        if severity and log_severity != severity.upper():
            continue

        results.append(log)

        if len(results) >= limit:
            break

    return results


def get_error_summary(logs: list[Any]) -> dict[str, Any]:

    summary = {
        "total_errors": 0,
        "total_critical": 0,
        "services": {},
    }

    for log in logs:
        severity = str(
            get_field(log, "severity", "level", default="")
        ).upper()

        service = get_field(log, "service", default="unknown")

        if severity not in ("ERROR", "CRITICAL"):
            continue

        if service not in summary["services"]:
            summary["services"][service] = {
                "ERROR": 0,
                "CRITICAL": 0,
            }

        summary["services"][service][severity] += 1

        if severity == "ERROR":
            summary["total_errors"] += 1
        else:
            summary["total_critical"] += 1

    return summary


def check_service_health(
    logs: list[Any],
    service: str,
) -> dict[str, Any]:

    service_logs = [
        log for log in logs
        if get_field(log, "service") == service
    ]

    if not service_logs:
        return {
            "service": service,
            "status": "NO DATA",
            "total_logs": 0,
            "error_count": 0,
            "critical_count": 0,
        }

    error_count = sum(
        1 for log in service_logs
        if str(get_field(log, "severity", "level", default="")).upper()
        == "ERROR"
    )

    critical_count = sum(
        1 for log in service_logs
        if str(get_field(log, "severity", "level", default="")).upper()
        == "CRITICAL"
    )

    if critical_count > 0:
        status = "UNHEALTHY"
    elif error_count >= 3:
        status = "DEGRADED"
    else:
        status = "HEALTHY"

    return {
        "service": service,
        "status": status,
        "total_logs": len(service_logs),
        "error_count": error_count,
        "critical_count": critical_count,
    }


def get_related_incidents(
    incidents: list[Any],
    service: str,
    limit: int = 5,
) -> list[dict[str, Any]]:

    if limit <= 0:
        raise ValueError("limit must be greater than zero")

    results = []

    for incident in incidents:

        if hasattr(incident, "to_dict"):
            incident = incident.to_dict()

        elif not isinstance(incident, dict):
            continue

        if incident.get("service") == service:
            results.append(incident)

    results.sort(
        key=lambda item: item.get("start_time", ""),
        reverse=True,
    )

    return results[:limit]
