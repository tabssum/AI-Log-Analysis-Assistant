from dataclasses import dataclass
from typing import Protocol

from incident_correlator import Incident
import vector_store


class VectorStoreInterface(Protocol):
    def search(
        self,
        query: str,
        n_results: int = 5,
        service: str | None = None,
    ):
        ...


@dataclass
class IncidentEvidence:
    incident_id: str
    investigation_query: str
    retrieved_chunks: list


def get_incident_data(incident):
    if hasattr(incident, "to_dict"):
        return incident.to_dict()

    if isinstance(incident, dict):
        return incident

    raise TypeError("Unsupported incident format")


def build_investigation_query(incident) -> str:
    """Build a contextual search query from an incident."""

    incident_data = get_incident_data(incident)

    service = incident_data.get("service", "unknown")
    severity = incident_data.get("severity", "UNKNOWN")
    title = incident_data.get("title", "")
    start_time = incident_data.get("start_time", "")
    end_time = incident_data.get("end_time", "")

    anomalies = incident_data.get("anomalies", [])

    anomaly_descriptions = []

    for anomaly in anomalies:

        if hasattr(anomaly, "to_dict"):
            anomaly = anomaly.to_dict()

        if isinstance(anomaly, dict):

            description = (
                anomaly.get("description")
                or anomaly.get("rule_id")
                or anomaly.get("category")
                or anomaly.get("message")
            )

            if description:
                anomaly_descriptions.append(str(description))

    unique_descriptions = list(
        dict.fromkeys(anomaly_descriptions)
    )

    anomaly_context = ", ".join(unique_descriptions)

    query = (
        f"Investigate {service} service incident. "
        f"Severity: {severity}. "
        f"Incident title: {title}. "
        f"Incident time range: {start_time} to {end_time}. "
        f"Related anomalies: {anomaly_context}. "
        f"Find relevant logs, preceding events, failure patterns "
        f"and possible causes."
    )

    return query


def retrieve_incident_evidence(
    incident,
    vector_store: VectorStoreInterface,
    n_results: int = 5,
) -> IncidentEvidence:

    if n_results < 1:
        raise ValueError("n_results must be greater than zero")

    incident_data = get_incident_data(incident)

    investigation_query = build_investigation_query(incident)

    service = incident_data.get("service")
    source_id = incident_data.get("source_id")

    retrieved_chunks = vector_store.search(
        query=investigation_query,
        n_results=n_results,
        service=service,
        source_id=source_id,
    )

    return IncidentEvidence(
        incident_id=incident_data["incident_id"],
        investigation_query=investigation_query,
        retrieved_chunks=retrieved_chunks,
    )