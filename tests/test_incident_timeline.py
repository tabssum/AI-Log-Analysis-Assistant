
from investigation_agent import build_incident_timeline


def test_timeline_sorts_events_chronologically():

    evidence = [
        {
            "text": (
                "2026-11-30T10:03:00 CRITICAL payment-service "
                "Out of memory\n"
                "2026-11-30T10:01:00 INFO payment-service "
                "Processing payment\n"
                "2026-11-30T10:02:00 ERROR payment-service "
                "Connection timed out"
            )
        }
    ]

    timeline = build_incident_timeline(evidence)

    timestamps = [
        event["timestamp"] for event in timeline
    ]

    assert timestamps == [
        "2026-11-30T10:01:00",
        "2026-11-30T10:02:00",
        "2026-11-30T10:03:00",
    ]


def test_timeline_removes_duplicate_events():

    evidence = [
        {
            "text": (
                "2026-11-30T10:02:00 ERROR payment-service "
                "Connection timed out\n"
                "2026-11-30T10:02:00 ERROR payment-service "
                "Connection timed out"
            )
        }
    ]

    timeline = build_incident_timeline(evidence)

    assert len(timeline) == 1


def test_timeline_extracts_event_details():

    evidence = [
        {
            "text": (
                "2026-11-30T10:02:00 ERROR payment-service "
                "Connection timed out"
            )
        }
    ]

    timeline = build_incident_timeline(evidence)

    assert timeline[0]["timestamp"] == "2026-11-30T10:02:00"
    assert timeline[0]["severity"] == "ERROR"
    assert timeline[0]["event"] == (
        "payment-service Connection timed out"
    )


def test_timeline_handles_empty_evidence():

    timeline = build_incident_timeline([])

    assert timeline == []
