
from investigation_tools import (
    search_logs,
    get_error_summary,
    check_service_health,
    get_related_incidents,
)
from log_normalizer import NormalizedLogEvent


sample_logs = [
    {
        "timestamp": "2026-12-01T10:00:00",
        "service": "payment-service",
        "severity": "ERROR",
        "message": "Payment gateway timeout",
    },
    {
        "timestamp": "2026-12-01T10:01:00",
        "service": "auth-service",
        "severity": "INFO",
        "message": "User login successful",
    },
    {
        "timestamp": "2026-12-01T10:02:00",
        "service": "payment-service",
        "severity": "CRITICAL",
        "message": "Payment service unavailable",
    },
]


def test_search_logs_by_service():
    results = search_logs(sample_logs, service="payment-service")
    assert len(results) == 2


def test_search_logs_by_severity():
    results = search_logs(sample_logs, severity="CRITICAL")
    assert len(results) == 1


def test_search_logs_by_service_and_severity():
    results = search_logs(
        sample_logs,
        service="payment-service",
        severity="ERROR",
    )
    assert len(results) == 1


def test_search_logs_respects_result_limit():
    results = search_logs(
        sample_logs,
        service="payment-service",
        limit=1,
    )
    assert len(results) == 1


def test_error_summary():
    summary = get_error_summary(sample_logs)

    assert summary["total_errors"] == 1
    assert summary["total_critical"] == 1
    assert summary["services"]["payment-service"]["ERROR"] == 1
    assert summary["services"]["payment-service"]["CRITICAL"] == 1


def test_unhealthy_service():
    health = check_service_health(sample_logs, "payment-service")

    assert health["status"] == "UNHEALTHY"
    assert health["critical_count"] == 1


def test_healthy_service():
    health = check_service_health(sample_logs, "auth-service")

    assert health["status"] == "HEALTHY"


def test_service_with_no_logs():
    health = check_service_health(sample_logs, "order-service")

    assert health["status"] == "NO DATA"


def test_related_incidents():

    sample_incidents = [
        {
            "incident_id": "INC-0001",
            "service": "payment-service",
            "severity": "HIGH",
            "title": "Payment timeout",
            "start_time": "2026-12-01T10:00:00",
        },
        {
            "incident_id": "INC-0002",
            "service": "auth-service",
            "severity": "MEDIUM",
            "title": "Login failures",
            "start_time": "2026-12-01T11:00:00",
        },
        {
            "incident_id": "INC-0003",
            "service": "payment-service",
            "severity": "CRITICAL",
            "title": "Gateway unavailable",
            "start_time": "2026-12-02T10:00:00",
        },
    ]

    results = get_related_incidents(
        sample_incidents,
        service="payment-service",
    )

    assert len(results) == 2
    assert results[0]["incident_id"] == "INC-0003"
    assert results[1]["incident_id"] == "INC-0001"


def test_operational_tools_support_normalized_log_events():

    normalized_logs = [
        NormalizedLogEvent(
            event_id="event-001",
            line_number=1,
            timestamp="2026-12-01T10:00:00",
            level="ERROR",
            message="Payment gateway timeout",
            source="application",
            service="payment-service",
            raw_log="2026-12-01T10:00:00 ERROR payment-service Payment gateway timeout",
        ),
        NormalizedLogEvent(
            event_id="event-002",
            line_number=2,
            timestamp="2026-12-01T10:01:00",
            level="CRITICAL",
            message="Payment service unavailable",
            source="application",
            service="payment-service",
            raw_log="2026-12-01T10:01:00 CRITICAL payment-service Payment service unavailable",
        ),
    ]

    results = search_logs(
        normalized_logs,
        service="payment-service",
        severity="ERROR",
    )

    assert len(results) == 1

    summary = get_error_summary(normalized_logs)

    assert summary["total_errors"] == 1
    assert summary["total_critical"] == 1

    health = check_service_health(
        normalized_logs,
        "payment-service",
    )

    assert health["status"] == "UNHEALTHY"
