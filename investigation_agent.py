from typing import TypedDict, List, Dict, Any

from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama

from llm import DEFAULT_OLLAMA_MODEL, DEFAULT_OLLAMA_BASE_URL
from langgraph.graph import StateGraph, START, END
from incident_retriever import retrieve_incident_evidence
from vector_store import ChromaVectorStore


class InvestigationState(TypedDict):
    incident: Dict[str, Any]
    retrieved_evidence: List[Any]
    investigation_analysis: str
    observed_facts: List[str]
    root_cause: str
    confidence_level: str
    supporting_evidence: List[str]
    recommendations: List[str]


class InvestigationResult(BaseModel):
    investigation_analysis: str = Field(
        description="Write a 4 to 6 sentence chronological incident analysis."
    )

    observed_facts: List[str] = Field(
        description="Return at least 3 factual observations from the logs when available."
    )

    root_cause: str = Field(
        description="State a probable cause or Undetermined. Do not invent causes."
    )

    confidence_level: str = Field(
        description="Low, Medium or High with evidence-based reasoning."
    )

    supporting_evidence: List[str] = Field(
        description="Return specific log observations supporting the hypothesis."
    )

    recommendations: List[str] = Field(
        description="Return 3 practical investigation or remediation steps."
    )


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
    You are an SRE investigating a production incident.

    Use ONLY the log evidence below.

    INCIDENT:
    {incident}

    LOG EVIDENCE:
    {evidence_text}

    Complete the following:

    1. INVESTIGATION ANALYSIS
    Write 4 to 6 sentences.
    Explain the event sequence.
    Explain what is known and what remains unknown.

    2. OBSERVED FACTS
    List at least 3 facts directly visible in the logs, if available.
    Do not include assumptions.

    3. ROOT CAUSE
    Give the most likely hypothesis.
    If the logs cannot establish the cause, say Undetermined.
    Do not confuse correlation with causation.

    4. CONFIDENCE
    Choose Low, Medium or High.
    Explain the confidence based on the evidence.

    5. SUPPORTING EVIDENCE
    List specific log observations that support the hypothesis.
    Mention conflicting or incomplete evidence where relevant.

    6. RECOMMENDATIONS
    Provide 3 specific actions.
    Each action must relate to the supplied evidence.

    Important:
    - Never invent log events.
    - Never invent configuration changes.
    - Never invent network conditions.
    - An observed event is not automatically the root cause.
    - Do not return empty fields when the evidence allows an answer.
    - Be concise and technically precise.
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

    return {
        "investigation_analysis": result.investigation_analysis,
        "observed_facts": result.observed_facts,
        "root_cause": result.root_cause,
        "confidence_level": result.confidence_level,
        "supporting_evidence": result.supporting_evidence,
        "recommendations": result.recommendations,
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
    """Build and compile the incident investigation graph."""

    if vector_store is None:
        vector_store = ChromaVectorStore()

    graph = StateGraph(InvestigationState)

    graph.add_node(
        "retrieve_evidence",
        lambda state: retrieve_evidence(state, vector_store),
    )

    graph.add_node("analyze_incident", analyze_incident)

    graph.add_edge(START, "retrieve_evidence")
    graph.add_edge("retrieve_evidence", "analyze_incident")
    graph.add_edge("analyze_incident", END)

    return graph.compile()

