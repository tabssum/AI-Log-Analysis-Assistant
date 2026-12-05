from tempfile import TemporaryDirectory

from log_parser import parse_log_lines
from chunker import create_event_chunks
from vector_store import ChromaVectorStore
from incident_retriever import retrieve_incident_evidence
from incident_correlator import Incident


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

assert len(entries) == 10

print("Parsed entries:", len(entries))


print("\nStep 2: Creating chunks...")

chunks = create_event_chunks(
    entries,
    context_entries=2,
)

assert len(chunks) > 0

print("Created chunks:", len(chunks))


print("\nStep 3: Creating temporary ChromaDB...")

with TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:

    vector_store = ChromaVectorStore(
        persistence_path=temp_dir,
        collection_name="real_rag_test",
    )

    print("\nStep 4: Generating embeddings and storing chunks...")

    stored_count = vector_store.add_chunks(
        chunks=chunks,
        source="sample_payment_logs.log",
        source_id="rag-test-payment-001",
    )

    assert stored_count == len(chunks)

    print("Stored chunks:", stored_count)


    print("\nStep 5: Creating test incident...")

    incident = Incident(
        incident_id="INC-TEST-001",
        service="payment-service",
        severity="CRITICAL",
        title="Payment gateway failure",
        start_time="2026-11-30T10:02:00",
        end_time="2026-11-30T10:04:00",
        anomaly_count=3,
        anomalies=[
            {
                "rule_id": "CONNECTION_TIMEOUT",
                "description": "Connection timed out",
            },
            {
                "rule_id": "OUT_OF_MEMORY",
                "description": "Out of memory",
            },
            {
                "rule_id": "SERVICE_UNAVAILABLE",
                "description": "Service unavailable",
            },
        ],
    )


    print("\nStep 6: Retrieving evidence...")

    evidence = retrieve_incident_evidence(
        incident=incident,
        vector_store=vector_store,
        n_results=3,
    )


    print("\nInvestigation query:")
    print(evidence.investigation_query)


    print("\nRetrieved evidence:")

    for index, result in enumerate(
        evidence.retrieved_chunks,
        start=1,
    ):

        print(f"\n--- Result {index} ---")
        print("Distance:", result.distance)
        print("Metadata:", result.metadata)
        print("Text:")
        print(result.text)


    assert len(evidence.retrieved_chunks) > 0

# Verify that every retrieved chunk belongs to the investigated service.
for result in evidence.retrieved_chunks:
    assert result.metadata["service"] == "payment-service"

# Verify that unrelated service logs are not retrieved.
retrieved_text = "\n".join(
    result.text
    for result in evidence.retrieved_chunks
).lower()

assert "auth-service" not in retrieved_text

assert (
    "payment" in retrieved_text
    or "gateway" in retrieved_text
    or "timeout" in retrieved_text
)

print("Service filter validation passed.")
print("All retrieved chunks belong to payment-service.")
print("\nReal RAG retrieval test passed!")

print("\nTemporary test database cleaned up.")