from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from database import get_db
from models import Incident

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
def investigate_incident(
    request: IncidentRequest,
    db: Session = Depends(get_db),
):
    try:
        # 1. Normalize incoming logs.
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

        # 2. Build incident information.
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

        # 3. Prepare LangGraph state.
        state = {
            "incident": incident,
            "logs": normalized_logs,
            "incidents": [],
            "retrieved_evidence": [],
            "investigation_analysis": "",
            "root_cause": "",
            "recommendations": [],
        }

        # 4. Run the investigation.
        result = investigation_graph.invoke(state)

        validation_result = result.get("validation_result") or {}
        recommendations = result.get("recommendations", [])

        investigation_report = result.get(
            "investigation_analysis", ""
        )
        root_cause = result.get("root_cause")
        confidence_level = result.get("confidence_level")

        # 5. Check whether this incident already exists.
        db_incident = (
            db.query(Incident)
            .filter(Incident.incident_id == request.incident_id)
            .first()
        )

        # 6. Insert a new record or update the existing record.
        if db_incident is None:
            db_incident = Incident(
                incident_id=request.incident_id,
                service=request.service,
                severity=request.severity,
                title=request.title,
                start_time=request.start_time,
                end_time=request.end_time,
            )
            db.add(db_incident)

        db_incident.service = request.service
        db_incident.severity = request.severity
        db_incident.title = request.title
        db_incident.start_time = request.start_time
        db_incident.end_time = request.end_time
        db_incident.investigation_report = investigation_report
        db_incident.root_cause = root_cause
        db_incident.confidence_level = confidence_level
        db_incident.recommendations = recommendations
        db_incident.validation_result = validation_result

        # 7. Save the investigation in PostgreSQL.
        db.commit()

        # 8. Return the API response.
        observations = [
            log.to_dict()
            for log in normalized_logs
        ]

        return {
            "incident_id": request.incident_id,
            "service": request.service,
            "status": (
                "completed"
                if validation_result.get("valid")
                else "completed_with_validation_issues"
            ),
            "investigation_report": investigation_report,
            "root_cause": root_cause,
            "confidence_level": confidence_level,
            "recommendations": recommendations,
            "validation_result": validation_result,
            "incident_timeline": result.get("incident_timeline", []),
            "normalized_log_count": len(observations),
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Incident investigation failed: {str(exc)}",
        ) from exc

@app.get("/incidents")
def get_all_incidents(db: Session = Depends(get_db)):

    incidents = (
        db.query(Incident)
        .order_by(Incident.created_at.desc())
        .all()
    )

    return [
        {
            "incident_id": incident.incident_id,
            "service": incident.service,
            "severity": incident.severity,
            "title": incident.title,
            "root_cause": incident.root_cause,
            "confidence_level": incident.confidence_level,
            "created_at": incident.created_at,
        }
        for incident in incidents
    ]


@app.get("/incidents/{incident_id}")
def get_incident_by_id(
    incident_id: str,
    db: Session = Depends(get_db),
):
    incident = (
        db.query(Incident)
        .filter(Incident.incident_id == incident_id)
        .first()
    )

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail=f"Incident {incident_id} not found",
        )

    return {
        "incident_id": incident.incident_id,
        "service": incident.service,
        "severity": incident.severity,
        "title": incident.title,
        "start_time": incident.start_time,
        "end_time": incident.end_time,
        "investigation_report": incident.investigation_report,
        "root_cause": incident.root_cause,
        "confidence_level": incident.confidence_level,
        "recommendations": incident.recommendations,
        "validation_result": incident.validation_result,
        "created_at": incident.created_at,
    }
