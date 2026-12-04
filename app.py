
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from log_pipeline import process_log_contents
from vector_store import ChromaVectorStore
from investigation_agent import build_investigation_graph


# --------------------------------------------------
# 1. Initialize FastAPI
# --------------------------------------------------

app = FastAPI(
    title="AI Log Intelligence API",
    description="API for AI-powered incident investigation",
    version="1.0.0",
)


# --------------------------------------------------
# 2. Initialize persistent vector store and graph
# --------------------------------------------------

vector_store = ChromaVectorStore(
    persistence_path=".cache/chroma_db",
)

investigation_graph = build_investigation_graph(
    vector_store=vector_store,
)


# --------------------------------------------------
# 3. API request models
# --------------------------------------------------

class IncidentRequest(BaseModel):

    incident_id: str
    service: str
    severity: str
    title: str

    start_time: str
    end_time: str

    source_id: str = Field(
        description="Existing ChromaDB source ID containing indexed logs"
    )

    log_contents: str = Field(
        min_length=1,
        description="Raw log contents for operational investigation tools"
    )


# --------------------------------------------------
# 4. Health endpoint
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "AI Log Intelligence API",
        "vector_store_count": vector_store.count(),
    }


# --------------------------------------------------
# 5. Incident investigation endpoint
# --------------------------------------------------

@app.post("/investigate")
def investigate_incident(request: IncidentRequest):

    try:

        # Convert incoming raw logs into normalized records.
        normalized_logs = process_log_contents(
            log_contents=request.log_contents,
            source="api",
            service=request.service,
        )

        if not normalized_logs:
            raise HTTPException(
                status_code=400,
                detail="No valid log entries could be parsed.",
            )

        # Build incident information.
        incident = {
            "incident_id": request.incident_id,
            "service": request.service,
            "severity": request.severity,
            "title": request.title,
            "start_time": request.start_time,
            "end_time": request.end_time,
            "source_id": request.source_id,
            "anomalies": [],
        }

        # Prepare initial LangGraph state.
        state = {
            "incident": incident,
            "logs": normalized_logs,
            "incidents": [],
            "retrieved_evidence": [],
            "investigation_analysis": "",
            "root_cause": "",
            "recommendations": [],
        }

        # Execute the existing investigation workflow.
        result = investigation_graph.invoke(state)

        # Convert normalized records into JSON-compatible dictionaries.
        observations = [
            log.to_dict()
            for log in normalized_logs
        ]

        # Return investigation results.
        return {
            "incident_id": request.incident_id,
            "service": request.service,
            "status": (
                "completed"
                if result.get("validation_result", {}).get("valid")
                else "completed_with_validation_issues"
            ),
            "investigation_report": result.get(
                "investigation_analysis",
                ""
            ),
            "root_cause": result.get("root_cause"),
            "confidence_level": result.get("confidence_level"),
            "recommendations": result.get("recommendations", []),
            "validation_result": result.get("validation_result"),
            "incident_timeline": result.get("incident_timeline", []),
            "normalized_log_count": len(observations),
        }

    except HTTPException:
        raise

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Incident investigation failed: {str(exc)}",
        ) from exc
