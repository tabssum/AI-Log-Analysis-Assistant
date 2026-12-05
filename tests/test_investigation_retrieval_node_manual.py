from investigation_agent import retrieve_evidence


class MockVectorStore:

    def search(self, query, n_results=5, service=None, source_id=None):
        print("\n===== MOCK VECTOR STORE =====")
        print("Query:", query)
        print("Requested results:", n_results)
        print("Service filter:", service)

        return [
            {
                "text": (
                    "payment-service ERROR Gateway connection timed out"
                ),
                "metadata": {
                    "service": "payment-service",
                    "source": "payment.log",
                },
                "distance": 0.15,
            },
            {
                "text": (
                    "payment-service ERROR Gateway connection failed"
                ),
                "metadata": {
                    "service": "payment-service",
                    "source": "payment.log",
                },
                "distance": 0.20,
            },
        ]


state = {
    "incident": {
        "incident_id": "INC-001",
        "service": "payment-service",
        "severity": "CRITICAL",
        "title": "Payment gateway connection failures",
        "start_time": "2026-11-30 10:05:00",
        "end_time": "2026-11-30 10:05:03",
        "anomalies": [],
    },
    "retrieved_evidence": [],
    "investigation_analysis": "",
    "root_cause": "",
    "recommendations": [],
}

result = retrieve_evidence(state, MockVectorStore())

print("\n===== RETRIEVED EVIDENCE =====")
print(result)