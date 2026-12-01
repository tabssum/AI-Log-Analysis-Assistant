from investigation_validator import validate_investigation


investigation = {
    "investigation_analysis": (
        "Payment gateway connection timed out. "
        "Payment request failed. The service became unavailable."
    ),
    "observed_facts": [
        "Connection timed out while contacting bank gateway",
        "Payment gateway request failed",
        "Service unavailable after gateway failure",
    ],
    "root_cause": "Undetermined",
    "confidence_level": "Low",
    "supporting_evidence": [
        "Connection timed out while contacting bank gateway",
        "Payment gateway request failed",
    ],
    "recommendations": [
        "Verify payment gateway configuration",
        "Check payment service memory usage",
        "Analyze network connectivity",
    ],
}

evidence = [
    "Connection timed out while contacting bank gateway",
    "Payment gateway request failed",
    "Out of memory during payment processing",
    "Service unavailable after gateway failure",
]

result = validate_investigation(investigation, evidence)

print("\n===== VALIDATION RESULT =====")
print(result)

assert result["valid"] is True
assert result["issues"] == []

print("\nInvestigation validator test passed!")