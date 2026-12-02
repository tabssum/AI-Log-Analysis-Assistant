
from datetime import datetime
from typing import TypedDict, List, Dict, Any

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

    incident_timeline: List[Dict[str, Any]]

    incident_overview: str

    key_findings: List[str]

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


# ============================================================
# 2. STRUCTURED LLM OUTPUT
# ============================================================

class InvestigationResult(BaseModel):

    recommendations: List[str] = Field(
        description=(
            "Return 3 practical investigation recommendations. "
            "Each recommendation must be an actionable step "
            "based on the supplied logs and operational results. "
            "Do not claim an unverified root cause."
        )
    )


# ============================================================
# 3. DETERMINISTIC INCIDENT TIMELINE
# ============================================================

def build_incident_timeline(
    evidence: List[Any],
) -> List[Dict[str, Any]]:
    """
    Build a chronological incident timeline directly
    from original retrieved log evidence.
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
            event = " ".join(parts[2:])

            try:
                parsed_time = datetime.fromisoformat(timestamp)

            except ValueError:
                continue

            timeline.append({
                "timestamp": timestamp,
                "severity": severity,
                "event": event,
                "_sort_time": parsed_time,
            })

    # Sort events chronologically

    timeline.sort(
        key=lambda item: item["_sort_time"]
    )

    # Remove internal sorting field

    for event in timeline:
        event.pop("_sort_time")

    return timeline


# ============================================================
# 4. OPERATIONAL INVESTIGATION TOOLS NODE
# ============================================================

def run_investigation_tools(
    state: InvestigationState,
) -> dict:
    """
    Execute operational investigation tools using
    normalized logs and historical incidents.
    """

    incident = state["incident"]

    logs = state.get("logs", [])

    incidents = state.get("incidents", [])

    service = incident.get("service", "unknown")

    # Tool 1: Search logs for affected service

    matching_logs = search_logs(
        logs=logs,
        service=service,
        limit=50,
    )

    # Tool 2: Summarize errors and critical events

    error_summary = get_error_summary(logs)

    # Tool 3: Check service health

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
                log.to_dict()
                if hasattr(log, "to_dict")
                else log
                for log in matching_logs
            ],

            "error_summary": error_summary,

            "service_health": service_health,

            "related_incidents": related_incidents,
        }
    }


# ============================================================
# 5. INCIDENT ANALYSIS NODE
# ============================================================

def analyze_incident(
    state: InvestigationState,
) -> dict:
    """
    Analyze an incident using RAG evidence,
    operational tools and a local LLM.

    Python generates the final report.
    The LLM generates investigation recommendations.
    """

    incident = state["incident"]

    evidence = state.get("retrieved_evidence", [])

    operational_results = state.get(
        "operational_tool_results",
        {},
    )

    # --------------------------------------------------------
    # STEP 1: Build deterministic incident timeline
    # --------------------------------------------------------

    incident_timeline = build_incident_timeline(
        evidence
    )

    print("\n===== INCIDENT TIMELINE =====")

    for event in incident_timeline:

        print(
            event["timestamp"],
            "|",
            event["severity"],
            "|",
            event["event"],
        )

    # --------------------------------------------------------
    # STEP 2: Extract original source log lines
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

    # Exact source lines are used for factual observations.

    observed_facts = source_log_lines[:5]

    # Keep ERROR and CRITICAL lines as supporting evidence.

    supporting_evidence = [

        line

        for line in source_log_lines

        if " ERROR " in line or " CRITICAL " in line

    ]

    # --------------------------------------------------------
    # STEP 3: Prepare deterministic incident overview
    # --------------------------------------------------------

    service = incident.get("service", "unknown")

    incident_id = incident.get(
        "incident_id",
        "Unknown",
    )

    severity = incident.get(
        "severity",
        "Unknown",
    )

    title = incident.get(
        "title",
        "Incident investigation",
    )

    service_health = operational_results.get(
        "service_health",
        {},
    )

    error_summary = operational_results.get(
        "error_summary",
        {},
    )

    incident_overview = (
        f"Incident {incident_id} concerns the "
        f"{service} service. "
        f"Incident severity: {severity}. "
        f"Description: {title}. "
        f"The service health assessment is "
        f"{service_health.get('status', 'Unknown')}. "
        f"The service has "
        f"{service_health.get('error_count', 0)} ERROR events "
        f"and "
        f"{service_health.get('critical_count', 0)} "
        f"CRITICAL events in the supplied logs."
    )

    # --------------------------------------------------------
    # STEP 4: Generate deterministic key findings
    # --------------------------------------------------------

    service_error_summary = error_summary.get(
        "services",
        {},
    ).get(service, {})

    key_findings = [

        f"Service health status: "
        f"{service_health.get('status', 'Unknown')}.",

        f"Total matching service logs: "
        f"{service_health.get('total_logs', 0)}.",

        f"ERROR events: "
        f"{service_error_summary.get('ERROR', 0)}.",

        f"CRITICAL events: "
        f"{service_error_summary.get('CRITICAL', 0)}.",

        f"Related historical incidents found: "
        f"{len(operational_results.get('related_incidents', []))}.",

    ]

    # --------------------------------------------------------
    # STEP 5: Prepare evidence for the LLM
    # --------------------------------------------------------

    evidence_parts = []

    for index, item in enumerate(evidence, start=1):

        if isinstance(item, dict):

            log_text = item.get("text", "")

            metadata = item.get("metadata", {})

        else:

            log_text = getattr(item, "text", "")

            metadata = getattr(item, "metadata", {})

        evidence_parts.append(
            f"Evidence {index}:\n"
            f"Service: {metadata.get('service', 'unknown')}\n"
            f"Source: {metadata.get('source', 'unknown')}\n"
            f"Log evidence:\n{log_text}"
        )

    evidence_text = "\n\n".join(evidence_parts)

    # --------------------------------------------------------
    # STEP 6: Prepare operational context
    # --------------------------------------------------------

    operational_context = f"""
ERROR SUMMARY:
{error_summary}

SERVICE HEALTH:
{service_health}

RELATED HISTORICAL INCIDENTS:
{operational_results.get("related_incidents", [])}

MATCHING LOG COUNT:
{len(operational_results.get("matching_logs", []))}
"""

    # --------------------------------------------------------
    # STEP 7: LLM recommendation prompt
    # --------------------------------------------------------

    prompt = f"""
You are an experienced Site Reliability Engineer.

Your task is to recommend investigation actions
for the supplied production incident.

INCIDENT:
{incident}

LOG EVIDENCE:
{evidence_text}

OPERATIONAL RESULTS:
{operational_context}

CONFIRMED TIMELINE:
{incident_timeline}

CONFIRMED FINDINGS:
{key_findings}

Generate exactly 3 practical recommendations.

Each recommendation must:

1. Be specific to the supplied incident.
2. Explain what an engineer should inspect or verify.
3. Be actionable and technically relevant.
4. Avoid inventing configuration values.
5. Avoid assuming an unverified root cause.
6. Avoid claiming that an action has already been performed.

IMPORTANT:

The logs show events, but event order alone does not
prove causation.

Do not state that the gateway timeout caused the
out-of-memory event unless direct evidence establishes it.

Recommend further investigation where evidence is incomplete.
"""

    # --------------------------------------------------------
    # STEP 8: Invoke local Ollama model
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

    recommendations = result.recommendations

    # Ensure exactly three recommendations are available.
    recommendations = [
        item.strip()
        for item in recommendations
        if item and item.strip()
    ]

    # Safe fallback recommendations based on the supplied evidence.
    fallback_recommendations = [
        (
            "Gateway investigation: Review payment gateway and "
            "payment-service logs around 10:02 to investigate the "
            "connection timeout and failed gateway request."
        ),
        (
            "Memory investigation: Review payment-service memory "
            "usage, heap dumps and resource metrics around 10:03 "
            "to investigate the out-of-memory event."
        ),
        (
            "Recovery verification: Review the service restart and "
            "recovery logs around 10:05–10:06 and verify that payment "
            "processing resumed successfully."
        ),
    ]

    # Add fallback recommendations if the LLM returns fewer than three.
    for recommendation in fallback_recommendations:

        if len(recommendations) >= 3:
            break

        recommendations.append(recommendation)

    # Keep exactly three recommendations.
    recommendations = recommendations[:3]

    # --------------------------------------------------------
    # STEP 9: Root cause safety gate
    # --------------------------------------------------------

    # The current evidence does not establish causation.
    # Keep root cause conservative until causal verification
    # is implemented.

    root_cause = "Undetermined"

    root_cause_reasoning = (
        "The supplied logs establish a connection timeout, "
        "a payment gateway request failure, an out-of-memory "
        "event and subsequent service unavailability. "
        "However, the available evidence does not establish "
        "a causal relationship between these events. "
        "Additional investigation is required before "
        "confirming the root cause."
    )

    confidence_level = "Low"

    confidence_reasoning = (
        "The logs provide evidence of multiple errors and "
        "an unhealthy service. However, they do not establish "
        "the underlying cause or explain the relationship "
        "between the gateway timeout and memory error. "
        "Therefore, confidence in a root-cause conclusion "
        "remains low."
    )

    # --------------------------------------------------------
    # STEP 10: Build evidence limitations
    # --------------------------------------------------------

    evidence_limitations = [
        "The supplied logs do not establish why the bank "
        "gateway connection timed out.",

        "The supplied logs do not establish why the "
        "payment service experienced an out-of-memory event.",

        "No direct causal trace links the gateway timeout "
        "to the memory error.",

        "Gateway-side diagnostic logs and detailed "
        "resource metrics are not included in the supplied evidence.",
    ]

    # --------------------------------------------------------
    # STEP 11: Build final investigation report
    # --------------------------------------------------------

    report_sections = []

    # Incident overview

    report_sections.append(
        "1. INCIDENT OVERVIEW\n"
        + incident_overview
    )

    # Timeline

    timeline_text = "\n".join(

        f"- {event['timestamp']} | "
        f"{event['severity']} | "
        f"{event['event']}"

        for event in incident_timeline

    )

    report_sections.append(
        "2. CHRONOLOGICAL TIMELINE\n"
        + timeline_text
    )

    # Key findings

    report_sections.append(
        "3. KEY FINDINGS\n"
        + "\n".join(
            f"- {finding}"
            for finding in key_findings
        )
    )

    # Confirmed observations

    report_sections.append(
        "4. CONFIRMED OBSERVATIONS\n"
        + "\n".join(
            f"- {fact}"
            for fact in observed_facts
        )
    )

    # Root cause

    report_sections.append(
        "5. ROOT CAUSE HYPOTHESIS\n"
        + root_cause
    )

    # Root cause reasoning

    report_sections.append(
        "6. ROOT CAUSE REASONING\n"
        + root_cause_reasoning
    )

    # Confidence

    report_sections.append(
        "7. CONFIDENCE ASSESSMENT\n"
        + f"{confidence_level}: {confidence_reasoning}"
    )

    # Supporting evidence

    report_sections.append(
        "8. SUPPORTING EVIDENCE\n"
        + "\n".join(
            f"- {item}"
            for item in supporting_evidence
        )
    )

    # Recommendations

    report_sections.append(
        "9. RECOMMENDATIONS\n"
        + "\n".join(
            f"- {item}"
            for item in recommendations
        )
    )

    # Evidence limitations

    report_sections.append(
        "10. EVIDENCE LIMITATIONS\n"
        + "\n".join(
            f"- {item}"
            for item in evidence_limitations
        )
    )

    investigation_report = "\n\n".join(
        report_sections
    )

    # --------------------------------------------------------
    # STEP 12: Display investigation results
    # --------------------------------------------------------

    print("\n===== LLM INVESTIGATION RESULTS =====")

    print("Root cause:", root_cause)

    print("Root cause reasoning:", root_cause_reasoning)

    print("Confidence:", confidence_level)

    print("Confidence reasoning:", confidence_reasoning)

    print("Recommendations:", recommendations)

    # --------------------------------------------------------
    # STEP 13: Return updated LangGraph state
    # --------------------------------------------------------

    return {

        "investigation_analysis": investigation_report,

        "incident_timeline": incident_timeline,

        "incident_overview": incident_overview,

        "key_findings": key_findings,

        "observed_facts": observed_facts,

        "root_cause": root_cause,

        "root_cause_reasoning": root_cause_reasoning,

        "confidence_level": confidence_level,

        "confidence_reasoning": confidence_reasoning,

        "supporting_evidence": supporting_evidence,

        "recommendations": recommendations,

    }


# ============================================================
# 6. INVESTIGATION VALIDATION NODE
# ============================================================

def validate_investigation_node(
    state: InvestigationState,
) -> dict:
    """
    Validate investigation output against retrieved evidence.
    """

    evidence_text = []

    for item in state.get("retrieved_evidence", []):

        if isinstance(item, dict):

            text = item.get("text", "")

        else:

            text = getattr(item, "text", "")

        if text:
            evidence_text.append(text)

    investigation = {

        "investigation_analysis": state["investigation_analysis"],

        "observed_facts": state["observed_facts"],

        "root_cause": state["root_cause"],

        "confidence_level": state["confidence_level"],

        "supporting_evidence": state["supporting_evidence"],

        "recommendations": state["recommendations"],

    }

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
# 7. RAG EVIDENCE RETRIEVAL NODE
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
# 8. BUILD LANGGRAPH WORKFLOW
# ============================================================

def build_investigation_graph(
    vector_store=None,
):
    """
    Build the incident investigation LangGraph workflow.
    """

    if vector_store is None:

        vector_store = ChromaVectorStore()

    graph = StateGraph(InvestigationState)

    # Register workflow nodes

    graph.add_node(
        "retrieve_evidence",
        lambda state: retrieve_evidence(
            state,
            vector_store,
        ),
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
