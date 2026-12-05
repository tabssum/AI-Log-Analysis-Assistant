# AI-Powered Log Intelligence & Incident Investigation Platform

An intelligent log analysis and incident investigation platform built with Python, LangGraph, Retrieval-Augmented Generation (RAG), FastAPI, PostgreSQL, ChromaDB and Streamlit.

The platform processes application logs, detects anomalies, correlates related events, retrieves relevant evidence and generates structured incident investigation reports.

## Key Features

- **Multi-format Log Processing:** Parse and normalize application, JSON and Syslog logs.
- **Multiline Log Grouping:** Combine related multiline log entries into meaningful events.
- **Anomaly Detection:** Identify suspicious patterns using rule-based and statistical detection.
- **Incident Correlation:** Correlate related log events to support incident investigation.
- **RAG-Based Evidence Retrieval:** Retrieve relevant log context using embeddings and ChromaDB.
- **LangGraph Investigation Workflow:** Execute structured investigation stages with evidence validation.
- **Root Cause Analysis:** Generate evidence-based root cause assessments with confidence levels.
- **Investigation Recommendations:** Provide actionable recommendations based on available evidence.
- **REST API:** Expose investigation capabilities through FastAPI.
- **Incident Persistence:** Store investigation reports and metadata in PostgreSQL.
- **Interactive Dashboard:** Explore incidents, investigate issues and review historical reports through Streamlit.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Investigation Orchestration | LangGraph |
| Local LLM | Ollama |
| Embeddings | nomic-embed-text |
| Vector Database | ChromaDB |
| Backend API | FastAPI |
| Relational Database | PostgreSQL |
| ORM | SQLAlchemy |
| Frontend | Streamlit |
| Testing | Pytest |

## System Architecture

```mermaid
flowchart TD
    A[Application Logs] --> B[Log Ingestion and Normalization]
    B --> C[Format Detection and Parsing]
    C --> D[Anomaly Detection]
    D --> E[Incident Correlation]
    E --> F[Evidence Retrieval - ChromaDB]
    F --> G[LangGraph Investigation Workflow]
    G --> H[Investigation Analysis]
    H --> I[Evidence Validation]
    I --> J[Investigation Report]
    J --> K[PostgreSQL]
    J --> L[FastAPI]
    L --> M[Streamlit Dashboard]
```

## Investigation Workflow

The LangGraph investigation workflow follows these stages:

1. Retrieve relevant log evidence.
2. Execute investigation tools.
3. Analyze the incident and available evidence.
4. Validate investigation findings.
5. Generate the investigation report, confidence level and recommendations.

The workflow uses structured orchestration and evidence validation. Root causes are reported as undetermined when the available evidence is insufficient.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check API health |
| POST | `/investigate` | Investigate an incident |
| GET | `/incidents` | Retrieve incident history |
| GET | `/incidents/{incident_id}` | Retrieve incident details |

Interactive API documentation is available at `/docs` when the FastAPI server is running.

**Important:** The `source_id` supplied to an investigation must correspond to an existing source indexed in ChromaDB. Logs submitted through the API are not automatically embedded or indexed.

## Project Structure

```text
AI-Log-Analysis-Assistant/
│
├── dashboard/
│   └── dashboard.py
│
├── docs/
│   ├── api/
│   ├── architecture/
│   ├── database/
│   └── setup/
│
├── tests/
│
├── app.py
├── database.py
├── models.py
├── create_tables.py
├── investigation_agent.py
├── investigation_tools.py
├── incident_correlator.py
├── incident_retriever.py
├── vector_store.py
├── embeddings.py
├── chunker.py
├── log_parser.py
├── log_normalizer.py
├── log_pipeline.py
├── multiline_processor.py
├── log_format_detector.py
├── json_log_parser.py
├── syslog_parser.py
├── format_aware_pipeline.py
├── rule_based_detector.py
├── statistical_detector.py
├── pytest.ini
├── requirements.txt
└── README.md
```

Additional backend modules are maintained in the project root to preserve existing import compatibility.

## Installation and Setup

Refer to the detailed installation guide:

`docs/setup/installation_guide.md`

The general setup sequence is:

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies.
4. Configure Ollama and download the required models.
5. Configure PostgreSQL and create the database.
6. Set the `DB_PASSWORD` environment variable.
7. Create database tables.
8. Start the FastAPI backend.
9. Launch the Streamlit dashboard.

## Running the Application

### Start FastAPI

```powershell
uvicorn app:app --reload
```

API URL:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### Start Streamlit Dashboard

```powershell
streamlit run dashboard/dashboard.py
```

### Run Automated Tests

```powershell
pytest -q
```

## Documentation

Detailed technical documentation is available under `docs/`:

- System architecture
- Data flow
- API documentation
- Database design
- Installation and setup guide

## Current Project Status

The project includes log ingestion, anomaly detection, RAG-based evidence retrieval, LangGraph investigation, REST API integration, PostgreSQL persistence and an interactive Streamlit dashboard.

Automated test suite: **16 tests passing**.

## Future Enhancements

- Automated log ingestion from live infrastructure.
- Real-time incident detection and alerting.
- Advanced incident correlation.
- Improved investigation analytics and visualization.
- Authentication and role-based access control.

## Author

Developed as an industry-oriented AI engineering project demonstrating practical applications of Generative AI, RAG, workflow orchestration, backend development and intelligent log analysis.