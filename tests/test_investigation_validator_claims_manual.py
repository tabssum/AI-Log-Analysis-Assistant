from investigation_validator import is_supported, split_evidence_into_events


evidence = [
    "2026-11-30T10:00:00 INFO payment-service Payment gateway connection established",
    "2026-11-30T10:02:00 ERROR payment-service Connection timed out while contacting bank gateway",
    "2026-11-30T10:02:05 ERROR payment-service Payment gateway request failed",
    "2026-11-30T10:03:00 CRITICAL payment-service Out of memory during payment processing",
    "2026-11-30T10:04:00 ERROR payment-service Service unavailable after gateway failure",
    "2026-11-30T10:05:00 INFO payment-service Restarting payment service",
    "2026-11-30T10:06:00 INFO payment-service Service recovered",
]

events = split_evidence_into_events(evidence)


# Test 1: Correct paraphrase with correct timestamp
claim_1 = "The payment gateway connection was established at 10:00:00"

# Test 2: Same event, incorrect timestamp
claim_2 = "The payment gateway connection was established at 10:02:00"

# Test 3: Unsupported causal claim
claim_3 = "The connection timeout was caused by a lack of available resources"

# Test 4: Fabricated event
claim_4 = "The database was hacked and deleted at 10:04:00"


print("\n===== CLAIM VALIDATION TESTS =====")

result_1 = is_supported(claim_1, events)
result_2 = is_supported(claim_2, events)
result_3 = is_supported(claim_3, events)
result_4 = is_supported(claim_4, events)

print("Test 1 - Correct paraphrase:", result_1)
print("Test 2 - Incorrect timestamp:", result_2)
print("Test 3 - Unsupported cause:", result_3)
print("Test 4 - Fabricated event:", result_4)


# Expected behavior
assert result_1 is True, "Correct paraphrase should be supported"
assert result_2 is False, "Incorrect timestamp should be rejected"
assert result_3 is False, "Unsupported cause should be rejected"
assert result_4 is False, "Fabricated event should be rejected"

print("\nAll claim validation tests passed!")