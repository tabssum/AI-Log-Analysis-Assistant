from investigation_agent import InvestigationState


state: InvestigationState = {
    "incident": {
        "incident_id": "INC-001",
        "service": "payment-service",
        "severity": "CRITICAL",
    },
    "retrieved_evidence": [],
    "investigation_analysis": "",
    "root_cause": "",
    "recommendations": [],
}

print("Investigation state created successfully.")
print(state)