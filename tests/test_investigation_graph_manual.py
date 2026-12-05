from investigation_agent import build_investigation_graph


graph = build_investigation_graph()

state = {
    "incident": {
        "incident_id": "INC-001",
        "service": "payment-service",
        "severity": "CRITICAL",
        "title": "Payment service connection failures",
    },
    "retrieved_evidence": [
        {
            "text": (
                "2026-11-30 10:05:01 payment-service "
                "ERROR Connection timed out while connecting to gateway"
            )
        },
        {
            "text": (
                "2026-11-30 10:05:02 payment-service "
                "ERROR Gateway connection failed after 3 retries"
            )
        },
        {
            "text": (
                "2026-11-30 10:05:03 payment-service "
                "CRITICAL Payment request processing failed"
            )
        },
    ],
    "investigation_analysis": "",
    "root_cause": "",
    "recommendations": [],
}

result = graph.invoke(state)

print("\n===== LANGGRAPH INVESTIGATION RESULT =====")

print("\n===== ANALYSIS =====")
print(result["investigation_analysis"])

print("\n===== PROBABLE ROOT CAUSE =====")
print(result["root_cause"])

print("\n===== RECOMMENDATIONS =====")
for recommendation in result["recommendations"]:
    print(f"- {recommendation}")