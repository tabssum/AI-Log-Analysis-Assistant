
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, JSON, String, Text

from database import Base


class Incident(Base):
    __tablename__ = "incidents"

    incident_id = Column(String(100), primary_key=True, index=True)
    service = Column(String(100), nullable=False)
    severity = Column(String(30), nullable=False)
    title = Column(String(255), nullable=False)

    start_time = Column(String(50))
    end_time = Column(String(50))

    investigation_report = Column(Text)
    root_cause = Column(Text)
    confidence_level = Column(String(30))

    recommendations = Column(JSON)
    validation_result = Column(JSON)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
