from typing import TypedDict, List, Dict, Any

from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama

from llm import DEFAULT_OLLAMA_MODEL, DEFAULT_OLLAMA_BASE_URL
from langgraph.graph import StateGraph, START, END


class InvestigationState(TypedDict):
    incident: Dict[str, Any]
    retrieved_evidence: List[Any]
    investigation_analysis: str
    root_cause: str
    recommendations: List[str]


class InvestigationResult(BaseModel):
    investigation_analysis: str = Field(
        description="Detailed analysis of the supplied log evidence"
    )
    root_cause: str = Field(
        description="Probable root cause, or Undetermined if evidence is insufficient"
    )
    recommendations: List[str] = Field(
        description="Actionable recommendations based on the evidence"
    )


def analyze_incident(state: InvestigationState) -> dict:
    """Analyze an incident using retrieved log evidence."""

    incident = state["incident"]
    evidence = state["retrieved_evidence"]

    evidence_text = "\n\n".join(
        str(item.text) if hasattr(item, "text") else str(item)
        for item in evidence
    )

    prompt = f"""
You are an AI Site Reliability Engineer investigating a production incident.

Analyze the incident using ONLY the supplied evidence.

Incident details:
{incident}

Retrieved log evidence:
{evidence_text}

Rules:
- Do not invent facts.
- Clearly distinguish observed facts from hypotheses.
- If evidence is insufficient, say so.
- Provide actionable recommendations tied to the evidence.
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
        "root_cause": result.root_cause,
        "recommendations": result.recommendations,
    }

def build_investigation_graph():
    """Build and compile the incident investigation graph."""

    graph = StateGraph(InvestigationState)

    graph.add_node("analyze_incident", analyze_incident)

    graph.add_edge(START, "analyze_incident")
    graph.add_edge("analyze_incident", END)

    return graph.compile()