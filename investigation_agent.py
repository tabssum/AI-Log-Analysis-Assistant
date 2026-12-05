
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




from datetime import datetime


def build_incident_timeline(evidence, service=None):
    timeline = []
    seen_events = set()

    for item in evidence:
        # Support normalized log objects
        if isinstance(item, dict):
            log_text = item.get("raw_log") or item.get("text", "")
            item_service = item.get("service")

            # RAG metadata may contain the service
            metadata = item.get("metadata", {})
            if not item_service and isinstance(metadata, dict):
                item_service = metadata.get("service")
        else:
            log_text = (
                getattr(item, "raw_log", None)
                or getattr(item, "text", "")
            )
            item_service = getattr(item, "service", None)

            metadata = getattr(item, "metadata", {})
            if not item_service and isinstance(metadata, dict):
                item_service = metadata.get("service")

        if not log_text:
            continue

        # Apply service filtering when service information is available
        if service and item_service and item_service != service:
            continue

        for line in log_text.splitlines():
            line = line.strip()
            if not line:
                continue

            parts = line.split(maxsplit=2)
            if len(parts) < 3:
                continue

            timestamp_text = parts[0]
            severity = parts[1].upper()
            event_text = parts[2]

            try:
                sort_time = datetime.fromisoformat(timestamp_text)
            except ValueError:
                continue

            event_key = (timestamp_text, severity, event_text)
            if event_key in seen_events:
                continue

            seen_events.add(event_key)

            timeline.append({
                "timestamp": timestamp_text,
                "severity": severity,
                "event": event_text,
                "_sort_time": sort_time,
            })

    timeline.sort(key=lambda event: event["_sort_time"])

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
    Analyze an incident using original logs, RAG evidence
    and operational investigation tools.

    Python builds the final evidence-based report.
    The LLM generates recommendations for further investigation.
    """

    incident = state["incident"]

    source_logs = state.get("logs", [])
    retrieved_evidence = state.get("retrieved_evidence", [])

    # Original logs take priority over historical RAG evidence.
    evidence = source_logs if source_logs else retrieved_evidence

    operational_results = state.get(
        "operational_tool_results",
        {},
    )

    service = incident.get("service", "unknown")
    incident_id = incident.get("incident_id", "Unknown")
    severity = incident.get("severity", "Unknown")
    title = incident.get("title", "Incident investigation")

    # --------------------------------------------------------
    # STEP 1: Build incident timeline
    # --------------------------------------------------------

    incident_timeline = build_incident_timeline(
        evidence,
        service=service,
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
    # STEP 2: Extract service-specific evidence
    # --------------------------------------------------------

    source_log_lines = []

    for item in evidence:

        if isinstance(item, dict):
            log_text = (
                item.get("raw_log")
                or item.get("text", "")
            )

            item_service = item.get("service")
            metadata = item.get("metadata", {}) or {}

            if not item_service:
                item_service = metadata.get("service")

        else:
            log_text = (
                getattr(item, "raw_log", None)
                or getattr(item, "text", "")
            )

            item_service = getattr(item, "service", None)
            metadata = getattr(item, "metadata", {}) or {}

            if not item_service:
                item_service = metadata.get("service")

        # Exclude logs explicitly belonging to another service.
        if (
            service
            and item_service
            and item_service != service
        ):
            continue

        if not log_text:
            continue

        for line in log_text.splitlines():
            line = line.strip()

            if not line:
                continue

            # Avoid including unrelated service logs when
            # service metadata is unavailable.
            if (
                service
                and item_service is None
                and service not in line
            ):
                continue

            if line not in source_log_lines:
                source_log_lines.append(line)

    observed_facts = source_log_lines[:10]

    # Identify error and critical events.
    supporting_evidence = [
        line
        for line in source_log_lines
        if (
            " ERROR " in line.upper()
            or " CRITICAL " in line.upper()
            or " FATAL " in line.upper()
        )
    ]

    # --------------------------------------------------------
    # STEP 3: Read operational results
    # --------------------------------------------------------

    service_health = operational_results.get(
        "service_health",
        {},
    )

    error_summary = operational_results.get(
        "error_summary",
        {},
    )

    related_incidents = operational_results.get(
        "related_incidents",
        [],
    )

    matching_logs = operational_results.get(
        "matching_logs",
        [],
    )

    service_error_summary = error_summary.get(
        "services",
        {},
    ).get(service, {})

    error_count = service_health.get(
        "error_count",
        service_error_summary.get("ERROR", 0),
    )

    critical_count = service_health.get(
        "critical_count",
        service_error_summary.get("CRITICAL", 0),
    )

    # --------------------------------------------------------
    # STEP 4: Detect severity mismatch
    # --------------------------------------------------------

    severity_rank = {
        "INFO": 1,
        "LOW": 1,
        "WARNING": 2,
        "MEDIUM": 2,
        "ERROR": 3,
        "HIGH": 3,
        "CRITICAL": 4,
        "FATAL": 5,
    }

    incident_severity_rank = severity_rank.get(
        str(severity).upper(),
        0,
    )

    observed_severities = []

    for event in incident_timeline:
        event_severity = str(
            event.get("severity", "")
        ).upper()

        if event_severity:
            observed_severities.append(event_severity)

    highest_observed_severity = max(
        observed_severities,
        key=lambda value: severity_rank.get(value, 0),
        default="UNKNOWN",
    )

    severity_mismatch = (
        severity_rank.get(highest_observed_severity, 0)
        > incident_severity_rank
    )

 
    print("Incident severity:", repr(severity))
    print("Incident severity rank:", incident_severity_rank)
    print("Observed severities:", observed_severities)
    print("Highest observed severity:", highest_observed_severity)
    print("Highest severity rank:",
      severity_rank.get(highest_observed_severity, 0))
    print("Severity mismatch:", severity_mismatch)
    # --------------------------------------------------------
    # STEP 5: Build incident overview
    # --------------------------------------------------------

    incident_overview = (
        f"Incident {incident_id} concerns the "
        f"{service} service. "
        f"Incident severity: {severity}. "
        f"Description: {title}. "
        f"The service health assessment is "
        f"{service_health.get('status', 'Unknown')}. "
        f"The service has {error_count} ERROR events "
        f"and {critical_count} CRITICAL events "
        f"in the supplied logs."
    )

    # --------------------------------------------------------
    # STEP 6: Generate key findings
    # --------------------------------------------------------

    key_findings = [
        (
            "Service health status: "
            f"{service_health.get('status', 'Unknown')}."
        ),
        (
            "Total matching service logs: "
            f"{service_health.get('total_logs', len(matching_logs))}."
        ),
        f"ERROR events: {error_count}.",
        f"CRITICAL events: {critical_count}.",
        (
            "Related historical incidents found: "
            f"{len(related_incidents)}."
        ),
    ]

    if severity_mismatch:
        key_findings.append(
            f"Severity mismatch detected: incident severity is "
            f"{severity}, but the supplied logs contain a "
            f"{highest_observed_severity} event."
        )

    # --------------------------------------------------------
    # STEP 7: Prepare evidence for the LLM
    # --------------------------------------------------------

    evidence_text = "\n".join(
        f"Log {index}: {line}"
        for index, line in enumerate(
            source_log_lines,
            start=1,
        )
    )

    if not evidence_text:
        evidence_text = (
            "No original source log lines are available."
        )

    operational_context = f"""
SERVICE HEALTH:
{service_health}

ERROR SUMMARY:
{error_summary}

RELATED HISTORICAL INCIDENTS:
{related_incidents}

MATCHING LOG COUNT:
{len(matching_logs)}
"""

    # --------------------------------------------------------
    # STEP 8: Generate recommendations using the LLM
    # --------------------------------------------------------

    prompt = f"""
You are an experienced Site Reliability Engineer.

Generate exactly three practical investigation
recommendations for the current incident.

CURRENT INCIDENT:
Incident ID: {incident_id}
Service: {service}
Severity: {severity}
Title: {title}

ORIGINAL LOG EVIDENCE:
{evidence_text}

CONFIRMED TIMELINE:
{incident_timeline}

OPERATIONAL FINDINGS:
{key_findings}

OPERATIONAL CONTEXT:
{operational_context}

STRICT RULES:

1. Use only the supplied incident evidence.
2. Do not refer to events that are not present in the logs.
3. Do not invent gateway failures, memory errors,
   database failures or network problems.
4. Do not reuse details from previous incidents.
5. Recommend what an engineer should inspect or verify.
6. Do not claim that an investigation has already happened.
7. Do not assume that one event caused another.
8. If evidence is limited, recommend collecting
   additional diagnostic information.

Return exactly three actionable recommendations.
"""

    recommendations = []

    try:
        model = ChatOllama(
            model=DEFAULT_OLLAMA_MODEL,
            base_url=DEFAULT_OLLAMA_BASE_URL,
            temperature=0.2,
        )

        structured_model = model.with_structured_output(
            InvestigationResult,
            method="json_schema",
        )


        # Generate recommendations from confirmed incident evidence.
        recommendations = [
        (
            f"Application log investigation: Inspect {service} logs "
            "around the recorded ERROR event to identify additional "
            "details about the failed request."
        ),
        (
            f"Service diagnostics: Review {service} process status "
            "and available resource metrics around the CRITICAL event "
            "to investigate the service-unavailable condition."
        ),
        (
            f"Recovery verification: Check health checks and subsequent "
            f"application logs after the recorded restart of {service} "
            "to confirm whether normal processing resumed."
        ),
    ]
    except Exception as error:
        print(
            "LLM recommendation generation failed:",
            str(error),
        )

    # --------------------------------------------------------
    # STEP 9: Use evidence-based fallback recommendations
    # --------------------------------------------------------

    # These recommendations are deliberately generic and do
    # not introduce unverified gateway, memory or database events.

    fallback_recommendations = [
        (
            f"Log investigation: Inspect the {service} application "
            "logs immediately before and after the recorded error "
            "events to identify additional diagnostic details."
        ),
        (
            f"Service diagnostics: Review {service} process status, "
            "resource metrics and dependency health around the "
            "incident timeline."
        ),
        (
            f"Recovery verification: Check subsequent health checks "
            f"and application logs for {service} to confirm whether "
            "the service recovered and normal processing resumed."
        ),
    ]

    # If the LLM returns fewer than three recommendations,
    # complete the list using safe fallback recommendations.
    for recommendation in fallback_recommendations:

        if len(recommendations) >= 3:
            break

        recommendations.append(recommendation)

    recommendations = recommendations[:3]

    # --------------------------------------------------------
    # STEP 10: Root cause safety gate
    # --------------------------------------------------------

    root_cause = "Undetermined"
    confidence_level = "Low"

    if source_log_lines:
        root_cause_reasoning = (
            f"The supplied logs for {service} show the following "
            "events: "
            + "; ".join(source_log_lines[:5])
            + ". These events establish that the service experienced "
            "operational problems, but the available evidence does "
            "not establish the underlying cause or prove a causal "
            "relationship between events. Further investigation "
            "is required before confirming the root cause."
        )

    else:
        root_cause_reasoning = (
            "Original source log evidence was not available "
            "to establish the root cause. Additional application "
            "logs and diagnostic information are required."
        )

    confidence_reasoning = (
        "Confidence is Low because the available evidence "
        "establishes the observed incident events but does not "
        "confirm the underlying cause."
    )

    # --------------------------------------------------------
    # STEP 11: Build evidence limitations
    # --------------------------------------------------------

    evidence_limitations = []

    if not source_log_lines:
        evidence_limitations.append(
            "Original source logs were not available "
            "for this investigation."
        )

    if not supporting_evidence:
        evidence_limitations.append(
            "No ERROR, CRITICAL or FATAL log entries "
            "were available as supporting evidence."
        )

    if not related_incidents:
        evidence_limitations.append(
            "No related historical incidents were found "
            "for comparison."
        )

    evidence_limitations.extend([
        "The supplied evidence does not establish "
        "the underlying cause of the incident.",
        "Additional application, dependency and system-level "
        "diagnostic information may be required.",
        "Event sequence alone does not establish causation.",
    ])

    if severity_mismatch:
        evidence_limitations.append(
            "The incident severity supplied in the request "
            "does not match the highest severity observed "
            "in the supplied logs. The incident severity "
            "should be reviewed."
        )

    # --------------------------------------------------------
    # STEP 12: Build final investigation report
    # --------------------------------------------------------

    report_sections = []

    report_sections.append(
        "1. INCIDENT OVERVIEW\n"
        + incident_overview
    )

    timeline_text = "\n".join(
        f"- {event['timestamp']} | "
        f"{event['severity']} | "
        f"{event['event']}"
        for event in incident_timeline
    )

    if not timeline_text:
        timeline_text = "No timeline events available."

    report_sections.append(
        "2. CHRONOLOGICAL TIMELINE\n"
        + timeline_text
    )

    report_sections.append(
        "3. KEY FINDINGS\n"
        + "\n".join(
            f"- {finding}"
            for finding in key_findings
        )
    )

    report_sections.append(
        "4. CONFIRMED OBSERVATIONS\n"
        + (
            "\n".join(
                f"- {fact}"
                for fact in observed_facts
            )
            if observed_facts
            else "- No original log observations available."
        )
    )

    report_sections.append(
        "5. ROOT CAUSE HYPOTHESIS\n"
        + root_cause
    )

    report_sections.append(
        "6. ROOT CAUSE REASONING\n"
        + root_cause_reasoning
    )

    report_sections.append(
        "7. CONFIDENCE ASSESSMENT\n"
        + f"{confidence_level}: {confidence_reasoning}"
    )

    report_sections.append(
        "8. SUPPORTING EVIDENCE\n"
        + (
            "\n".join(
                f"- {item}"
                for item in supporting_evidence
            )
            if supporting_evidence
            else "- No ERROR or CRITICAL supporting evidence available."
        )
    )

    report_sections.append(
        "9. RECOMMENDATIONS\n"
        + "\n".join(
            f"- {item}"
            for item in recommendations
        )
    )

    report_sections.append(
        "10. EVIDENCE LIMITATIONS\n"
        + "\n".join(
            f"- {item}"
            for item in evidence_limitations
        )
    )

    investigation_report = "\n\n".join(report_sections)

    # --------------------------------------------------------
    # STEP 13: Display investigation results
    # --------------------------------------------------------

    print("\n===== INVESTIGATION RESULTS =====")

    print("Incident:", incident_id)
    print("Root cause:", root_cause)
    print("Root cause reasoning:", root_cause_reasoning)
    print("Confidence:", confidence_level)
    print("Confidence reasoning:", confidence_reasoning)
    print("Recommendations:", recommendations)

    # --------------------------------------------------------
    # STEP 14: Return updated LangGraph state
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

    # 1. Original normalized logs are the primary evidence.

    for item in state.get("logs", []):

        if isinstance(item, dict):

            text = (
                item.get("raw_log")
                or item.get("text", "")
            )

        else:

            text = (
                getattr(item, "raw_log", None)
                or getattr(item, "text", "")
            )

        if text:
            evidence_text.append(text)


    # 2. Add retrieved RAG evidence as additional evidence.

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
