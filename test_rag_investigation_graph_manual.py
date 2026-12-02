
from tempfile import TemporaryDirectory
from datetime import datetime


from log_parser import parse_log_lines
from chunker import create_event_chunks, infer_service
from log_normalizer import normalize_log_entries
from vector_store import ChromaVectorStore
from investigation_agent import build_investigation_graph
from incident_correlator import Incident


# --------------------------------------------------
# STEP 1: Sample log data
# --------------------------------------------------

sample_logs = """
2026-11-30T10:00:00 INFO payment-service Payment gateway connection established
2026-11-30T10:01:00 INFO payment-service Processing customer payment
2026-11-30T10:02:00 ERROR payment-service Connection timed out while contacting bank gateway
2026-11-30T10:02:05 ERROR payment-service Payment gateway request failed
2026-11-30T10:03:00 CRITICAL payment-service Out of memory during payment processing
2026-11-30T10:04:00 ERROR payment-service Service unavailable after gateway failure
2026-11-30T10:05:00 INFO payment-service Restarting payment service
2026-11-30T10:06:00 INFO payment-service Service recovered
2026-11-30T10:07:00 INFO auth-service User login successful
2026-11-30T10:08:00 ERROR auth-service Failed password authentication
"""


# --------------------------------------------------
# STEP 2: Parse logs
# --------------------------------------------------

print("Step 1: Parsing logs...")

entries = parse_log_lines(sample_logs)

print("Parsed entries:", len(entries))

assert len(entries) == 10


# --------------------------------------------------
# STEP 3: Normalize log records
# --------------------------------------------------

print("\nStep 1.1: Normalizing log records...")

normalized_logs = []

for entry in entries:

    service = infer_service(entry)

    normalized_event = normalize_log_entries(
        entries=[entry],
        log_contents=sample_logs,
        source="sample_payment_logs.log",
        service=service,
    )

    normalized_logs.extend(normalized_event)


print("Normalized records:", len(normalized_logs))

assert len(normalized_logs) == 10


# Verify service distribution

print("\nService distribution:")

for log in normalized_logs:
    print(
        log.service,
        "|",
        log.level,
        "|",
        log.message,
    )


payment_logs = [
    log for log in normalized_logs
    if log.service == "payment-service"
]

auth_logs = [
    log for log in normalized_logs
    if log.service == "auth-service"
]

assert len(payment_logs) == 8
assert len(auth_logs) == 2


# --------------------------------------------------
# STEP 4: Create service-aware chunks
# --------------------------------------------------

print("\nStep 2: Creating service-aware chunks...")

chunks = create_event_chunks(
    entries,
    context_entries=2,
)

print("Created chunks:", len(chunks))

assert len(chunks) > 0


# --------------------------------------------------
# STEP 5: Create temporary vector database
# --------------------------------------------------

with TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:

    print("\nStep 3: Creating temporary ChromaDB...")

    vector_store = ChromaVectorStore(
        persistence_path=temp_dir,
        collection_name="rag_investigation_test",
    )


    # Store log chunks

    print("\nStep 4: Storing log chunks...")

    stored_count = vector_store.add_chunks(
        chunks=chunks,
        source="sample_payment_logs.log",
        source_id="rag-investigation-test-001",
    )

    print("Stored chunks:", stored_count)

    assert stored_count > 0


    # --------------------------------------------------
    # STEP 6: Build LangGraph workflow
    # --------------------------------------------------

    print("\nStep 5: Creating LangGraph investigation workflow...")

    graph = build_investigation_graph(vector_store)


    # --------------------------------------------------
    # STEP 7: Define current incident
    # --------------------------------------------------

    incident = {
        "incident_id": "INC-001",
        "service": "payment-service",
        "severity": "CRITICAL",
        "title": "Payment gateway connection failures",
        "start_time": "2026-11-30T10:02:00",
        "end_time": "2026-11-30T10:04:00",
        "anomalies": [
            {
                "rule_id": "CONNECTION_TIMEOUT",
                "description": "Connection timed out while contacting bank gateway",
            },
            {
                "rule_id": "OUT_OF_MEMORY",
                "description": "Out of memory during payment processing",
            },
            {
                "rule_id": "SERVICE_UNAVAILABLE",
                "description": "Service unavailable after gateway failure",
            },
        ],
    }


    # --------------------------------------------------
    # STEP 8: Historical incidents
    # --------------------------------------------------

    historical_incidents = [

        Incident(
            incident_id="INC-0098",
            service="payment-service",
            severity="HIGH",
            title="Previous payment gateway timeout",
            start_time="2026-11-20T10:00:00",
            end_time="2026-11-20T10:05:00",
            anomaly_count=2,
            anomalies=[],
        ),

        Incident(
            incident_id="INC-0099",
            service="auth-service",
            severity="MEDIUM",
            title="Authentication failures",
            start_time="2026-11-21T10:00:00",
            end_time="2026-11-21T10:05:00",
            anomaly_count=1,
            anomalies=[],
        ),
    ]


    # --------------------------------------------------
    # STEP 9: Prepare LangGraph state
    # --------------------------------------------------

    state = {
        "incident": incident,
        "logs": normalized_logs,
        "incidents": historical_incidents,
        "retrieved_evidence": [],
        "investigation_analysis": "",
        "root_cause": "",
        "recommendations": [],
    }


    # --------------------------------------------------
    # STEP 10: Execute investigation
    # --------------------------------------------------

    print("\nStep 6: Running agentic investigation...")

    result = graph.invoke(state)


# --------------------------------------------------
# Validate deterministic incident timeline
# --------------------------------------------------

    print("\n===== TIMELINE VALIDATION =====")

    timeline = result["incident_timeline"]

    # Exactly 8 payment-service events expected
    assert len(timeline) == 8, (
        f"Expected 8 timeline events, got {len(timeline)}"
    )

    # Verify chronological ordering
    timestamps = [
        datetime.fromisoformat(item["timestamp"])
        for item in timeline
    ]

    assert timestamps == sorted(timestamps), (
        "Timeline events are not in chronological order"
    )

    # Verify service isolation
    for item in timeline:
        assert "auth-service" not in item["event"].lower()

    # Verify first and last events
    assert timeline[0]["timestamp"] == "2026-11-30T10:00:00"

    assert timeline[-1]["timestamp"] == "2026-11-30T10:06:00"

    print("Timeline event count: PASSED")
    print("Chronological ordering: PASSED")
    print("Service isolation: PASSED")
    print("First and last event checks: PASSED")


    # --------------------------------------------------
    # STEP 11: Validate operational tools
    # --------------------------------------------------

    print("\n===== OPERATIONAL TOOL VALIDATION =====")

    tool_results = result["operational_tool_results"]


    # Tool 1: Search logs

    matching_logs = tool_results["matching_logs"]

    assert len(matching_logs) == 8

    print("Search logs: PASSED")


    # Tool 2: Error summary

    error_summary = tool_results["error_summary"]

    assert error_summary["total_errors"] == 4
    assert error_summary["total_critical"] == 1

    assert error_summary["services"]["payment-service"]["ERROR"] == 3
    assert error_summary["services"]["auth-service"]["ERROR"] == 1

    print("Error summary: PASSED")


    # Tool 3: Service health

    service_health = tool_results["service_health"]

    assert service_health["status"] == "UNHEALTHY"
    assert service_health["total_logs"] == 8
    assert service_health["error_count"] == 3
    assert service_health["critical_count"] == 1

    print("Service health: PASSED")


    # Tool 4: Related incidents

    related_incidents = tool_results["related_incidents"]

    assert len(related_incidents) == 1

    assert (
        related_incidents[0]["incident_id"]
        == "INC-0098"
    )

    print("Related incidents: PASSED")

    print("\nAll four operational investigation tools executed successfully!")


    # --------------------------------------------------
    # STEP 12: Validate investigation
    # --------------------------------------------------

    print("\n===== INVESTIGATION VALIDATION =====")

    assert result["validation_result"]["valid"] is True, (
        f"Investigation validation failed: "
        f"{result['validation_result']['issues']}"
    )

    print("Investigation validation passed!")


    # --------------------------------------------------
    # STEP 13: Display retrieved evidence
    # --------------------------------------------------

    print("\n===== INCIDENT INVESTIGATION =====")

    print(result["incident"])


    print("\n===== RETRIEVED EVIDENCE =====")

    evidence = result["retrieved_evidence"]

    assert len(evidence) > 0, "No evidence retrieved!"

    for index, item in enumerate(evidence, start=1):

        print(f"\n--- Evidence {index} ---")

        if isinstance(item, dict):

            print("Text:", item.get("text", ""))
            print("Metadata:", item.get("metadata", {}))

        elif hasattr(item, "text"):

            print("Text:", item.text)
            print("Metadata:", getattr(item, "metadata", {}))

        else:

            print(item)


    # --------------------------------------------------
    # STEP 14: Validate retrieved evidence
    # --------------------------------------------------

    print("\nStep 7: Validating evidence...")

    for item in evidence:

        if isinstance(item, dict):

            metadata = item.get("metadata", {})
            text = item.get("text", "")

        else:

            metadata = getattr(item, "metadata", {})
            text = getattr(item, "text", "")

        assert metadata.get("service") == "payment-service"
        assert "auth-service" not in text.lower()

    print("Evidence validation passed.")
    print("All retrieved evidence belongs to payment-service.")


# --------------------------------------------------
# STEP 15: Display investigation results
# --------------------------------------------------

print("\n===== INVESTIGATION ANALYSIS =====")

print(result["investigation_analysis"])


print("\n===== OBSERVED FACTS =====")

for fact in result["observed_facts"]:
    print("-", fact)


print("\n===== ROOT CAUSE HYPOTHESIS =====")

print(result["root_cause"])


print("\n===== CONFIDENCE LEVEL =====")

print(result["confidence_level"])


print("\n===== SUPPORTING EVIDENCE =====")

for evidence_item in result["supporting_evidence"]:
    print("-", evidence_item)


print("\n===== RECOMMENDATIONS =====")

for recommendation in result["recommendations"]:
    print("-", recommendation)


# --------------------------------------------------
# STEP 16: Final result
# --------------------------------------------------

print("\n======================================")
print("END-TO-END RAG INVESTIGATION PASSED!")
print("ALL FOUR INVESTIGATION TOOLS PASSED!")
print("INVESTIGATION VALIDATION PASSED!")
print("EVIDENCE VALIDATION PASSED!")
print("TEMPORARY DATABASE CLEANED UP!")
print("======================================")
