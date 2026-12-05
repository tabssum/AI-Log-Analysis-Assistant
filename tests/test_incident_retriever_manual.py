from incident_correlator import Incident
from incident_retriever import (
    build_investigation_query,
    retrieve_incident_evidence,
)


class MockVectorStore:

    def __init__(self):
        self.last_query = None
        self.last_n_results = None

    def search(self, query, n_results=5, **kwargs):

        self.last_query = query
        self.last_n_results = n_results

        return [
            {
                "text": "Mock log evidence",
                "metadata": {"source": "test.log"},
                "distance": 0.1,
            }
        ]


incident = Incident(
    incident_id="INC-0001",
    service="payment-service",
    severity="CRITICAL",
    title="payment-service incident: 3 anomalies detected",
    start_time="2026-11-30T10:00:00",
    end_time="2026-11-30T10:04:00",
    anomaly_count=3,
    anomalies=[
        {
            "rule_id": "CONNECTION_TIMEOUT",
            "description": "Connection timed out",
        },
        {
            "rule_id": "SERVICE_UNAVAILABLE",
            "description": "Service unavailable",
        },
        {
            "rule_id": "OUT_OF_MEMORY",
            "description": "Out of memory",
        },
    ],
)

# Test query generation
query = build_investigation_query(incident)

assert "payment-service" in query
assert "CRITICAL" in query
assert "Connection timed out" in query
assert "Service unavailable" in query
assert "Out of memory" in query

print("Investigation query generation passed.")

# Test retrieval using a mock vector store
mock_store = MockVectorStore()

evidence = retrieve_incident_evidence(
    incident=incident,
    vector_store=mock_store,
    n_results=3,
)

assert evidence.incident_id == "INC-0001"
assert mock_store.last_n_results == 3
assert mock_store.last_query is not None
assert len(evidence.retrieved_chunks) == 1

print("Incident evidence retrieval test passed.")
print("Incident ID:", evidence.incident_id)
print("Retrieved chunks:", len(evidence.retrieved_chunks))
print("All assertions passed.")