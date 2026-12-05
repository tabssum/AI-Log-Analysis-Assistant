import re
from typing import Dict, Any, List, Set


STOP_WORDS = {
    "the", "a", "an", "is", "was", "were", "are", "and", "or",
    "of", "to", "in", "on", "at", "by", "while", "after", "before",
    "during", "this", "that", "it", "as", "from", "with", "then",
    "becomes", "became", "initiated", "suggests", "suggest", "indicates",
    "appears", "occurred", "occur", "event", "error", "log",
}


def normalize_text(text: str) -> str:
    """Normalize text for comparison."""
    return " ".join(str(text).lower().split())


def extract_timestamp(text: str) -> str | None:
    """Extract a time component from a log or claim."""

    match = re.search(
        r"(?<!\d)(\d{2}:\d{2}:\d{2})(?!\d)",
        text,
    )

    if match:
        return match.group(1)

    return None


def extract_keywords(text: str) -> Set[str]:
    """Extract meaningful keywords from a statement."""

    text = normalize_text(text)

    # Remove timestamps before extracting keywords
    text = re.sub(
        r"\b\d{4}-\d{2}-\d{2}t\d{2}:\d{2}:\d{2}\b",
        " ",
        text,
    )

    text = re.sub(
        r"\b\d{2}:\d{2}:\d{2}\b",
        " ",
        text,
    )

    words = re.findall(r"[a-z0-9]+", text)

    return {
        word
        for word in words
        if word not in STOP_WORDS and len(word) > 1
    }


def split_evidence_into_events(evidence: List[str]) -> List[str]:
    """Split retrieved chunks into individual log events."""

    events = []

    for chunk in evidence:
        lines = str(chunk).splitlines()

        for line in lines:
            line = line.strip()

            if line:
                events.append(line)

    return events


def is_supported(
    statement: str,
    events: List[str],
    threshold: float = 0.80,
) -> bool:

    statement_keywords = extract_keywords(statement)

    if not statement_keywords:
        return False

    statement_timestamp = extract_timestamp(statement)

    for event in events:

        event_keywords = extract_keywords(event)

        if not event_keywords:
            continue

        # If the claim contains a timestamp,
        # require the evidence event to have the same time.
        if statement_timestamp:
            event_timestamp = extract_timestamp(event)

            if event_timestamp != statement_timestamp:
                continue

        matching_keywords = (
            statement_keywords & event_keywords
        )

        match_ratio = (
            len(matching_keywords) / len(statement_keywords)
        )

        if match_ratio >= threshold:
            return True

    return False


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

    # Split retrieved RAG chunks into individual log lines
    events = split_evidence_into_events(evidence)

    # Validate observed facts
    for fact in investigation["observed_facts"]:

        if not is_supported(fact, events):
            issues.append(
                f"Observed fact not sufficiently supported: {fact}"
            )

    # Validate supporting evidence
    for item in investigation["supporting_evidence"]:

        if not is_supported(item, events):
            issues.append(
                f"Supporting evidence not sufficiently supported: {item}"
            )

    # Validate root cause
    root_cause = investigation["root_cause"]

    if root_cause.lower().strip() != "undetermined":

        if not is_supported(root_cause, events):
            issues.append(
                "Root cause contains a claim not sufficiently "
                "supported by log evidence."
            )

    # Validate confidence level
    valid_confidence_levels = [
        "low",
        "medium",
        "high",
    ]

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

        if not investigation[field]:
            issues.append(
                f"Empty investigation field: {field}"
            )

    return {
        "valid": len(issues) == 0,
        "issues": issues,
    }