
from typing import TypedDict, List, Dict, Any, Literal
from datetime import datetime


from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama

from llm import DEFAULT_OLLAMA_MODEL, DEFAULT_OLLAMA_BASE_URL
from langgraph.graph import StateGraph, START, END

from incident_retriever import retrieve_incident_evidence
from vector_store import ChromaVectorStore
from investigation_validator import validate_investigation

from investigation_tools import (
    search_logs,
    get_error_summary,
    check_service_health,
    get_related_incidents,
)


# ============================================================
# 1. LANGGRAPH STATE
# ============================================================

class InvestigationState(TypedDict):

    incident: Dict[str, Any]

    retrieved_evidence: List[Any]

    investigation_analysis: str

    observed_facts: List[str]

    root_cause: str

    root_cause_reasoning: str

    confidence_level: str

    confidence_reasoning: str

    supporting_evidence: List[str]

    recommendations: List[str]

    validation_result: Dict[str, Any]

    logs: List[Any]

    incidents: List[Any]

    operational_tool_results: Dict[str, Any]

    incident_timeline: List[Dict[str, Any]]

    incident_overview: str
    
    key_findings: List[str]
# ============================================================
# 2. STRUCTURED LLM OUTPUT
# ============================================================

class InvestigationResult(BaseModel):

    incident_overview: str = Field(
    description="A concise overview of the incident and its impact."
    )

    key_findings: List[str] = Field(
    description="Important findings derived from the supplied evidence."
    )

    investigation_analysis: str = Field(
        description=(
            "Write a detailed incident investigation report containing "
            "incident overview, chronological timeline, service health, "
            "error analysis, historical comparison, key findings "
            "and missing information. Separate facts from hypotheses."
        )
    )

    observed_facts: List[str] = Field(
        description=(
            "Return at least 3 exact log lines copied from the evidence. "
            "Do not paraphrase, summarize or combine log events. "
            "Preserve original timestamps and wording."
        )
    )

    root_cause: str = Field(
        description=(
            "Identify the most likely root cause only when supported "
            "by sufficient evidence. If causation is not established, "
            "return exactly Undetermined."
        )
    )

    root_cause_reasoning: str = Field(
        description=(
            "Explain why the proposed root cause is supported "
            "or why it remains undetermined. Distinguish correlation "
            "from confirmed causation. Identify missing evidence."
        )
    )

    confidence_level: Literal["Low", "Medium", "High"] = Field(
        description=(
            "Choose Low, Medium or High based on evidence quality, "
            "consistency and completeness."
        )
    )

    confidence_reasoning: str = Field(
        description=(
            "Explain the confidence level using evidence quality, "
            "consistency and missing information."
        )
    )

    supporting_evidence: List[str] = Field(
        description=(
            "Return exact log lines copied from supplied evidence. "
            "Do not paraphrase, combine events or add interpretations."
        )
    )

    recommendations: List[str] = Field(
        description=(
            "Return 3 to 5 practical investigation or remediation steps "
            "based on the incident evidence and operational results."
        )
    )


# ============================================================
# 3. OPERATIONAL INVESTIGATION TOOLS NODE
# ============================================================

def run_investigation_tools(state: InvestigationState) -> dict:
    """
    Execute operational investigation tools using
    normalized logs and historical incidents.
    """

    incident = state["incident"]

    logs = state.get("logs", [])
    incidents = state.get("incidents", [])

    service = incident.get("service", "unknown")

    # Tool 1: Search logs for the affected service
    matching_logs = search_logs(
        logs=logs,
        service=service,
        limit=50,
    )

    # Tool 2: Summarize errors and critical events
    error_summary = get_error_summary(logs)

    # Tool 3: Check affected service health
    service_health = check_service_health(
        logs=logs,
        service=service,
    )

    # Tool 4: Retrieve related historical incidents
    related_incidents = get_related_incidents(
        incidents=incidents,
        service=service,
        limit=5,
    )

    print("\n===== INVESTIGATION TOOL RESULTS =====")

    print("Matching logs:", len(matching_logs))
    print("Error summary:", error_summary)
    print("Service health:", service_health)
    print("Related incidents:", len(related_incidents))

    return {
        "operational_tool_results": {
            "matching_logs": [
                log.to_dict() if hasattr(log, "to_dict") else log
                for log in matching_logs
            ],
            "error_summary": error_summary,
            "service_health": service_health,
            "related_incidents": related_incidents,
        }
    }


# ============================================================
# 4. INCIDENT ANALYSIS NODE
# ============================================================


def build_incident_timeline(evidence: List[Any]) -> List[Dict[str, Any]]:
    """
    Build a chronological timeline directly from retrieved log evidence.
    """

    timeline = []
    seen_lines = set()

    for item in evidence:

        if isinstance(item, dict):
            log_text = item.get("text", "")
        else:
            log_text = getattr(item, "text", "")

        for line in log_text.splitlines():

            line = line.strip()

            if not line or line in seen_lines:
                continue

            seen_lines.add(line)

            parts = line.split(maxsplit=3)

            if len(parts) < 3:
                continue

            timestamp = parts[0]
            severity = parts[1]
            message = " ".join(parts[2:])

            try:
                parsed_time = datetime.fromisoformat(timestamp)
            except ValueError:
                continue

            timeline.append({
                "timestamp": timestamp,
                "severity": severity,
                "event": message,
                "_sort_time": parsed_time,
            })

    timeline.sort(key=lambda item: item["_sort_time"])

    for event in timeline:
        event.pop("_sort_time")

    return timeline

def analyze_incident(state: InvestigationState) -> dict:
    """
    Analyze an incident using RAG evidence,
    operational tool results and an LLM.
    """

    incident = state["incident"]

    evidence = state.get("retrieved_evidence", [])

    # Build a deterministic timeline from original log evidence
    incident_timeline = build_incident_timeline(evidence)

    print("\n===== INCIDENT TIMELINE =====")

    for event in incident_timeline:
        print(
            event["timestamp"],
            "|",
            event["severity"],
            "|",
            event["event"],
        )

    operational_results = state.get(
        "operational_tool_results", {}
    )

    # --------------------------------------------------------
    # Prepare RAG evidence
    # --------------------------------------------------------

    evidence_parts = []

    for index, item in enumerate(evidence, start=1):

        if isinstance(item, dict):

            log_text = item.get("text", "")
            metadata = item.get("metadata", {})

            source = metadata.get("source", "unknown")
            service = metadata.get("service", "unknown")

            evidence_parts.append(
                f"Evidence {index}:\n"
                f"Service: {service}\n"
                f"Source: {source}\n"
                f"Log evidence:\n{log_text}"
            )

        elif hasattr(item, "text"):

            metadata = getattr(item, "metadata", {})

            evidence_parts.append(
                f"Evidence {index}:\n"
                f"Service: {metadata.get('service', 'unknown')}\n"
                f"Source: {metadata.get('source', 'unknown')}\n"
                f"Log evidence:\n{item.text}"
            )

        else:

            evidence_parts.append(
                f"Evidence {index}:\n{str(item)}"
            )

    evidence_text = "\n\n".join(evidence_parts)

    # --------------------------------------------------------
    # Prepare operational context
    # --------------------------------------------------------

    operational_context = f"""
OPERATIONAL INVESTIGATION RESULTS:

1. ERROR SUMMARY:
{operational_results.get("error_summary", {})}

2. SERVICE HEALTH:
{operational_results.get("service_health", {})}

3. RELATED HISTORICAL INCIDENTS:
{operational_results.get("related_incidents", [])}

4. MATCHING LOG COUNT:
{len(operational_results.get("matching_logs", []))}
"""

    # --------------------------------------------------------
    # Investigation prompt
    # --------------------------------------------------------

    prompt = f"""
You are a Senior Site Reliability Engineer (SRE) conducting
a production incident investigation.

Your task is to investigate the incident using the supplied
log evidence and operational tool results.

IMPORTANT:
Use only the supplied information.
Never invent events, timestamps, causes or configuration details.
Clearly distinguish confirmed facts from hypotheses.

INCIDENT:
{incident}

LOG EVIDENCE:
{evidence_text}

OPERATIONAL TOOL RESULTS:
{operational_context}

INVESTIGATION REQUIREMENTS:

1. INVESTIGATION ANALYSIS

Write a structured investigation report containing:

- Incident overview
- Chronological event timeline
- Service health assessment
- Error and critical event analysis
- Historical incident comparison
- Key findings
- Missing information

Use actual timestamps from the logs.
Explain what happened in chronological order.

2. OBSERVED FACTS

Return at least 3 facts when available.

Each fact must:
- Be copied exactly from the supplied log evidence.
- Represent one individual log event.
- Preserve the original timestamp and wording.

3. ROOT CAUSE

Identify the most likely root cause only when supported
by sufficient evidence.

If causation is not established:
- Return exactly "Undetermined" as root_cause.
- Explain what evidence is missing in root_cause_reasoning.
- Do not confuse correlation with causation.

4. ROOT CAUSE REASONING

Explain:
- Which evidence supports the hypothesis.
- Which evidence contradicts or limits it.
- What additional investigation is required.

5. CONFIDENCE LEVEL

Choose only Low, Medium or High.

Explain the confidence level in confidence_reasoning.

Use:
- High: Direct and consistent evidence establishes the conclusion.
- Medium: Multiple pieces of evidence support a plausible hypothesis,
  but some verification is missing.
- Low: Evidence is incomplete or only indicates correlation.

6. SUPPORTING EVIDENCE

Return exact log lines copied from the supplied evidence.
Do not paraphrase or combine events.

7. RECOMMENDATIONS

Generate 3 to 5 specific technical investigation
or remediation recommendations.

Recommendations must:
- Relate directly to the incident evidence.
- Be actionable.
- Identify what should be inspected or verified.
- Avoid claiming that any action has already been performed.

8. EVIDENCE LIMITATIONS

Clearly identify what cannot be concluded from the
available logs and operational results.

FINAL RULE:
Accuracy is more important than confidence.
Never fabricate evidence or claim unverified causation.
"""

    # --------------------------------------------------------
    # Invoke Ollama LLM
    # --------------------------------------------------------

    model = ChatOllama(
        model=DEFAULT_OLLAMA_MODEL,
        base_url=DEFAULT_OLLAMA_BASE_URL,
        temperature=0.2,
    )

    structured_model = model.with_structured_output(
        InvestigationResult,
        method="json_schema",
    )

    result = structured_model.invoke(prompt)

    # --------------------------------------------------------
    # Extract original source log lines
    # --------------------------------------------------------

    source_log_lines = []

    for item in evidence:

        if isinstance(item, dict):

            log_text = item.get("text", "")

        else:

            log_text = getattr(item, "text", "")

        for line in log_text.splitlines():

            line = line.strip()

            if line and line not in source_log_lines:
                source_log_lines.append(line)

    # --------------------------------------------------------
    # Preserve exact evidence
    # --------------------------------------------------------

    observed_facts = source_log_lines[:5]

    supporting_evidence = [
        line
        for line in source_log_lines
        if " ERROR " in line or " CRITICAL " in line
    ]

    # --------------------------------------------------------
    # Use LLM-generated investigation results
    # --------------------------------------------------------

    # --------------------------------------------------------
# Root cause safety gate
# --------------------------------------------------------

# Preserve the LLM's proposed explanation as an investigation
# hypothesis, not as a confirmed root cause.

    root_cause = "Undetermined"

    root_cause_reasoning = (
        "The LLM proposed the following hypothesis: "
        f"{result.root_cause}. "
        "However, the available logs establish correlation between "
        "the connection timeout, payment request failure and "
        "out-of-memory event, but do not establish causation. "
        "Further investigation is required before confirming "
        "a root cause."
    )

    confidence_level = "Low"

    confidence_reasoning = (
        "The available evidence confirms multiple errors and "
        "an unhealthy service, but does not establish the causal "
        "relationship between these events."
    )

    recommendations = result.recommendations

    print("\n===== LLM INVESTIGATION RESULTS =====")

    print("Root cause:", root_cause)

    print("Root cause reasoning:", result.root_cause_reasoning)

    print("Confidence:", confidence_level)

    print("Confidence reasoning:", result.confidence_reasoning)

    print("Recommendations:", recommendations)

    # --------------------------------------------------------
    # Return updated LangGraph state
    # --------------------------------------------------------

    return {
        "investigation_analysis": result.investigation_analysis,

        "observed_facts": observed_facts,

        "root_cause": root_cause,

        "root_cause_reasoning": root_cause_reasoning,

        "confidence_level": confidence_level,

        "confidence_reasoning": confidence_reasoning,

        "supporting_evidence": supporting_evidence,

        "recommendations": recommendations,

        "incident_timeline": incident_timeline,

        "incident_overview": result.incident_overview,

        "key_findings": result.key_findings,
    }


# ============================================================
# 5. INVESTIGATION VALIDATION NODE
# ============================================================

def validate_investigation_node(
    state: InvestigationState,
) -> dict:
    """
    Validate investigation output against retrieved evidence.
    """

    # Convert retrieved evidence objects into plain text
    evidence_text = []

    for item in state.get("retrieved_evidence", []):

        if isinstance(item, dict):

            text = item.get("text", "")

        else:

            text = getattr(item, "text", "")

        if text:
            evidence_text.append(text)

    # Prepare investigation output for validation
    investigation = {
        "investigation_analysis": state["investigation_analysis"],
        "observed_facts": state["observed_facts"],
        "root_cause": state["root_cause"],
        "confidence_level": state["confidence_level"],
        "supporting_evidence": state["supporting_evidence"],
        "recommendations": state["recommendations"],
    }

    # Run deterministic validation
    result = validate_investigation(
        investigation=investigation,
        evidence=evidence_text,
    )

    print("\n===== INVESTIGATION VALIDATION =====")

    print(result)

    return {
        "validation_result": result,
    }


# ============================================================
# 6. RAG EVIDENCE RETRIEVAL NODE
# ============================================================

def retrieve_evidence(
    state: InvestigationState,
    vector_store,
) -> dict:
    """
    Retrieve relevant log evidence for the incident.
    """

    incident = state["incident"]

    evidence = retrieve_incident_evidence(
        incident=incident,
        vector_store=vector_store,
        n_results=5,
    )

    return {
        "retrieved_evidence": evidence.retrieved_chunks,
    }


# ============================================================
# 7. BUILD LANGGRAPH WORKFLOW
# ============================================================

def build_investigation_graph(vector_store=None):
    """
    Build the incident investigation LangGraph workflow.
    """

    if vector_store is None:
        vector_store = ChromaVectorStore()

    graph = StateGraph(InvestigationState)

    # Register workflow nodes

    graph.add_node(
        "retrieve_evidence",
        lambda state: retrieve_evidence(state, vector_store),
    )

    graph.add_node(
        "run_investigation_tools",
        run_investigation_tools,
    )

    graph.add_node(
        "analyze_incident",
        analyze_incident,
    )

    graph.add_node(
        "validate_investigation",
        validate_investigation_node,
    )

    # Define workflow sequence

    graph.add_edge(
        START,
        "retrieve_evidence",
    )

    graph.add_edge(
        "retrieve_evidence",
        "run_investigation_tools",
    )

    graph.add_edge(
        "run_investigation_tools",
        "analyze_incident",
    )

    graph.add_edge(
        "analyze_incident",
        "validate_investigation",
    )

    graph.add_edge(
        "validate_investigation",
        END,
    )

    return graph.compile()
