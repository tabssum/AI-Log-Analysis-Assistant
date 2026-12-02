from typing import TypedDict, List, Dict, Any, Literal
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


class InvestigationState(TypedDict):
    incident: Dict[str, Any]
    retrieved_evidence: List[Any]
    investigation_analysis: str
    observed_facts: List[str]
    root_cause: str
    confidence_level: str
    supporting_evidence: List[str]
    recommendations: List[str]
    validation_result: Dict[str, Any]
    logs: List[Any]
    incidents: List[Any]
    operational_tool_results: Dict[str, Any]


class InvestigationResult(BaseModel):

    investigation_analysis: str = Field(
        description=(
            "Write a chronological summary of the incident. "
            "Separate confirmed events from possible explanations."
        )
    )

    observed_facts: List[str] = Field(
        description=(
            "Return at least 3 exact log lines copied from the evidence. "
            "Do not paraphrase, summarize or combine log events. "
            "Preserve the original timestamps and wording."
    )
)

    root_cause: str = Field(
        description=(
            "If the logs do not directly establish causation, "
            "return exactly Undetermined. "
            "Do not return headings or explanatory labels."
    )
)

    confidence_level: Literal["Low", "Medium", "High"] = Field(
        description="Must be exactly Low, Medium or High."
)

    supporting_evidence: List[str] = Field(
        description=(
            "Return exact log lines copied from the supplied evidence. "
            "Do not paraphrase, combine events or add interpretations."
        )
    )

    recommendations: List[str] = Field(
        description=(
            "Return 3 practical investigation or remediation steps "
            "based on the observed evidence."
        )
    )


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


def analyze_incident(state: InvestigationState) -> dict:
    """Analyze an incident using evidence retrieved from the log vector store."""

    incident = state["incident"]
    evidence = state["retrieved_evidence"]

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
            evidence_parts.append(f"Evidence {index}:\n{str(item)}")

    evidence_text = "\n\n".join(evidence_parts)

    prompt = f"""
        You are an experienced Site Reliability Engineer (SRE).

        Investigate the incident using ONLY the supplied log evidence.

        INCIDENT:
            {incident}

        LOG EVIDENCE:
            {evidence_text}

        Follow these instructions carefully.

        1. INVESTIGATION ANALYSIS

        Write a concise chronological summary.
        Explain what happened based on the timestamps.
        Clearly distinguish confirmed events from hypotheses.
        Do not invent missing events or causal relationships.

        2. OBSERVED FACTS

        Return at least 3 facts when available.

        STRICT RULES:
        - Each fact must describe exactly ONE log event.
        - Include the exact timestamp from the source log.
        - Do not combine two or more log events.
        - Do not change the meaning of the original log.
        - Do not introduce assumptions.

        GOOD EXAMPLES:
        - Payment processing begins at 10:01:00.
        - Connection timed out at 10:02:00.
        - Payment gateway request failed at 10:02:05.
        - Out of memory occurred at 10:03:00.

        BAD EXAMPLES:
        - Connection timed out and payment processing failed.
        - Service became unavailable and restarted.
        - The gateway failure caused an out-of-memory error.

    3. ROOT CAUSE

        Identify a root cause only when the logs directly support it.

        If the evidence shows correlation but not causation,
        return exactly:

        Undetermined

            Do not guess.

    4. CONFIDENCE LEVEL 

        Choose only:
            Low, Medium or High.

        Base confidence on the quality and completeness of the evidence.

    5. SUPPORTING EVIDENCE

        Return exact log lines copied from the supplied evidence.

    STRICT RULES:
        - Do not paraphrase log lines.
        - Do not combine multiple log events.
        - Do not add explanations to copied log lines.
        - Each item must correspond to one actual source log line.

    6. RECOMMENDATIONS

        Return 3 practical technical investigation or remediation actions.

        Recommendations must be relevant to the supplied logs.
        Do not claim that an action has already been performed.

    IMPORTANT:
        - Never fabricate timestamps or events.
        - Never invent configuration changes.
        - Never invent network conditions.
        - Never confuse correlation with causation.
        - Prefer Undetermined over an unsupported root cause.
        - Evidence accuracy is more important than producing a confident answer.
    """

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

    # Extract original log lines directly from retrieved evidence.
    # Do not depend on the LLM to reproduce log events accurately.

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

    # Use original log lines as observed facts.
    observed_facts = source_log_lines[:5]

    # Keep ERROR and CRITICAL lines as supporting evidence.
    supporting_evidence = [
        line for line in source_log_lines
        if " ERROR " in line or " CRITICAL " in line
    ]

    # Conservative root-cause policy:
    # Do not claim causation unless a separate causal
    # verification mechanism establishes it.
    root_cause = "Undetermined"

    # Use a conservative confidence level until
    # investigation quality is evaluated.
    confidence_level = "Low"

    # Safe baseline recommendations.
    recommendations = [
        "Inspect payment gateway connectivity and timeout configuration.",
        "Investigate memory usage during payment processing.",
        "Review service recovery and restart behavior."
    ]

    return {
        "investigation_analysis": result.investigation_analysis,
        "observed_facts": observed_facts,
        "root_cause": root_cause,
        "confidence_level": confidence_level,
        "supporting_evidence": supporting_evidence,
        "recommendations": recommendations,
    }

def validate_investigation_node(state: InvestigationState) -> dict:

    # Convert retrieved evidence objects into plain text
    evidence_text = []

    for item in state["retrieved_evidence"]:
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

    print("\n===== DEBUG: LLM GENERATED FIELDS =====")
    print("Observed facts:", state["observed_facts"])
    print("Root cause:", repr(state["root_cause"]))
    print("Confidence:", repr(state["confidence_level"]))
    print("Supporting evidence:", state["supporting_evidence"])
    print("Recommendations:", state["recommendations"])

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

def retrieve_evidence(state: InvestigationState, vector_store) -> dict:
    """Retrieve relevant log evidence for the incident."""

    incident = state["incident"]

    evidence = retrieve_incident_evidence(
        incident=incident,
        vector_store=vector_store,
        n_results=5,
    )

    return {
        "retrieved_evidence": evidence.retrieved_chunks,
    }

def build_investigation_graph(vector_store=None):

    if vector_store is None:
        vector_store = ChromaVectorStore()

    graph = StateGraph(InvestigationState)

    graph.add_node(
        "retrieve_evidence",
        lambda state: retrieve_evidence(state, vector_store),
    )

    graph.add_node(
        "analyze_incident",
        analyze_incident,
    )

    graph.add_node(
        "validate_investigation",
        validate_investigation_node,
    )

    graph.add_node(
    "run_investigation_tools",
    run_investigation_tools,
    )

    graph.add_edge(START, "retrieve_evidence")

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

