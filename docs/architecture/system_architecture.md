# System Architecture
## AI-Powered Log Intelligence & Incident Investigation Platform

## 1. Project Overview

This platform analyzes application and system logs, identifies potential anomalies, retrieves relevant historical evidence, and generates structured incident investigation reports.

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Programming Language | Python |
| API Framework | FastAPI |
| AI Orchestration | LangGraph |
| Local LLM | Ollama - Llama 3.2:1b |
| Embeddings | Ollama - nomic-embed-text |
| Vector Database | ChromaDB |
| Relational Database | PostgreSQL |
| ORM | SQLAlchemy |
| User Interface | Streamlit |
| Testing | Pytest |
| Containerization | Docker |
| CI/CD | GitHub Actions |

## 3. High-Level Architecture

```mermaid
flowchart TD
    A[Log Sources] --> B[Log Ingestion and Parsing]
    B --> C[Normalization and Multiline Processing]
    C --> D[Format-Aware Processing]
    D --> E[Detection and Incident Correlation]
    D --> F[Chunking and Embeddings]
    F --> G[ChromaDB Vector Store]
    E --> H[FastAPI]
    H --> I[LangGraph Investigation Workflow]
    G --> I
    I --> J[Evidence Analysis and Validation]
    J --> K[Investigation Report]
    K --> L[PostgreSQL]
    H --> M[Streamlit Dashboard]
    L --> M
```

## 4. Core Components

### 4.1 Log Ingestion
- Log parsing
- Log format detection
- JSON and Syslog parsing
- Multiline event grouping
- Log normalization

### 4.2 Detection and Correlation
- Rule-based anomaly detection
- Statistical anomaly detection
- Incident correlation

### 4.3 Retrieval-Augmented Generation
- Log chunking
- Embedding generation
- Vector storage using ChromaDB
- Service-aware evidence retrieval

### 4.4 Investigation Engine
- LangGraph investigation workflow
- Evidence retrieval
- Deterministic investigation tools
- Incident timeline generation
- Root-cause analysis
- Confidence assessment
- Recommendation generation
- Investigation validation

### 4.5 API Layer

FastAPI exposes these endpoints:

- GET /health
- POST /investigate
- GET /incidents
- GET /incidents/{incident_id}

### 4.6 Database Layer

PostgreSQL stores incident investigation records and related report information.

### 4.7 Dashboard

Streamlit provides:
- Dashboard overview
- Incident investigation interface
- Incident history
- Investigation reports

## 5. Investigation Workflow

1. Receive an incident investigation request.
2. Retrieve relevant log evidence.
3. Execute investigation tools.
4. Analyze the available evidence.
5. Validate investigation findings.
6. Generate a structured investigation report.
7. Persist the incident record in PostgreSQL.
8. Display the result through the dashboard.

## 6. Design Principles

- Evidence-based investigation
- Modular component design
- Explainable findings
- Conservative root-cause assessment
- Separation of vector retrieval and relational persistence
- Testable and maintainable Python components

## 7. Important Implementation Note

Logs submitted through the investigation API are processed by the investigation workflow. RAG retrieval uses sources already indexed in ChromaDB. API-submitted logs are not automatically embedded and indexed by the current API implementation.
