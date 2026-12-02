
from tempfile import TemporaryDirectory

from log_parser import parse_log_lines
from chunker import create_event_chunks
from vector_store import ChromaVectorStore
from investigation_agent import build_investigation_graph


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


print("Step 1: Parsing logs...")

entries = parse_log_lines(sample_logs)

print("Parsed entries:", len(entries))


print("\nStep 2: Creating service-aware chunks...")

chunks = create_event_chunks(
    entries,
    context_entries=2,
)

print("Created chunks:", len(chunks))


with TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:

    print("\nStep 3: Creating temporary ChromaDB...")

    vector_store = ChromaVectorStore(
        persistence_path=temp_dir,
        collection_name="rag_investigation_test",
    )

    print("\nStep 4: Storing log chunks...")

    stored_count = vector_store.add_chunks(
        chunks=chunks,
        source="sample_payment_logs.log",
        source_id="rag-investigation-test-001",
    )

    print("Stored chunks:", stored_count)

    assert stored_count > 0

    print("\nStep 5: Creating LangGraph investigation workflow...")

    graph = build_investigation_graph(vector_store)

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

    state = {
        "incident": incident,
        "retrieved_evidence": [],
        "investigation_analysis": "",
        "root_cause": "",
        "recommendations": [],
    }

    print("\nStep 6: Running agentic investigation...")

    result = graph.invoke(state)

    assert result["validation_result"]["valid"] is True, (
        f"Investigation validation failed: "
        f"{result['validation_result']['issues']}"
    )
    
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

print("\nEnd-to-end RAG investigation test passed!")
print("Temporary test database cleaned up.")
