from investigation_validator import validate_investigation


investigation = {
    "investigation_analysis": "The server was hacked and the database was deleted.",
    "observed_facts": [
        "The server was hacked",
        "The database was deleted",
    ],
    "root_cause": "The server was hacked by an attacker",
    "confidence_level": "Very High",
    "supporting_evidence": [
        "The database was deleted by an attacker",
    ],
    "recommendations": [
        "Investigate the server",
    ],
}

evidence = [
    "Connection timed out while contacting bank gateway",
    "Payment gateway request failed",
    "Out of memory during payment processing",
    "Service unavailable after gateway failure",
]

result = validate_investigation(investigation, evidence)

print("\n===== NEGATIVE VALIDATION RESULT =====")
print(result)

assert result["valid"] is False
assert len(result["issues"]) > 0

print("\nNegative validation test passed!")