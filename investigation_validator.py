from typing import Dict, Any, List


def normalize_text(text: str) -> str:
    """Normalize text for simple evidence comparison."""
    return " ".join(str(text).lower().split())


def validate_investigation(
    investigation: Dict[str, Any],
    evidence: List[str],
) -> Dict[str, Any]:

    issues = []

    required_fields = [
        "investigation_analysis",
        "observed_facts",
        "root_cause",
        "confidence_level",
        "supporting_evidence",
        "recommendations",
    ]

    # Check required fields
    for field in required_fields:
        if field not in investigation:
            issues.append(f"Missing required field: {field}")

    if issues:
        return {
            "valid": False,
            "issues": issues,
        }

    normalized_evidence = [
        normalize_text(item) for item in evidence
    ]

    def is_supported(statement: str) -> bool:
        normalized_statement = normalize_text(statement)

        return any(
            normalized_statement in source
            for source in normalized_evidence
        )

    # Validate observed facts
    for fact in investigation["observed_facts"]:
        if not is_supported(fact):
            issues.append(
                f"Observed fact not directly supported: {fact}"
            )

    # Validate supporting evidence
    for item in investigation["supporting_evidence"]:
        if not is_supported(item):
            issues.append(
                f"Supporting evidence not found in logs: {item}"
            )

    # Validate root cause
    root_cause = investigation["root_cause"]

    if root_cause.lower().strip() != "undetermined":
        if not is_supported(root_cause):
            issues.append(
                "Root cause contains a claim not directly found in evidence."
            )

    # Validate confidence level
    valid_confidence_levels = ["low", "medium", "high"]

    confidence = investigation["confidence_level"].lower().strip()

    if confidence not in valid_confidence_levels:
        issues.append(
            "Invalid confidence level. Use Low, Medium or High."
        )

    # Check for empty output sections
    for field in [
        "investigation_analysis",
        "observed_facts",
        "supporting_evidence",
        "recommendations",
    ]:
        value = investigation[field]

        if not value:
            issues.append(f"Empty investigation field: {field}")

    return {
        "valid": len(issues) == 0,
        "issues": issues,
    }