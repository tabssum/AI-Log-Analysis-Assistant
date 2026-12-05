# Installation and Setup Guide

## 1. Project Overview

**AI-Powered Log Intelligence & Incident Investigation Platform**

This project processes application logs, retrieves relevant evidence, and supports AI-assisted incident investigation.

### Technology Stack

- Python
- FastAPI
- Streamlit
- LangGraph
- Ollama
- ChromaDB
- PostgreSQL
- SQLAlchemy
- Pytest

## 2. System Prerequisites

Install the following software:

| Software | Requirement |
|---|---|
| Python | 3.10 or newer |
| PostgreSQL | Installed and running locally |
| Ollama | Installed and running locally |
| Git | For source-code management |
| Visual Studio Code | Recommended editor |

## 3. Get the Project Source Code

Clone the repository:

```powershell
git clone https://github.com/tabssum/AI-Log-Analysis-Assistant.git
cd AI-Log-Analysis-Assistant
```

## 4. Create the Python Environment

Create a virtual environment:

```powershell
py -3.10 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

## 5. Install Dependencies

Install the project packages:

```powershell
python -m pip install -r requirements.txt
```

## 6. Configure Ollama

Install Ollama and make sure its local service is running.

The project uses the `llama3.2` family for chat and `nomic-embed-text` for embeddings. Confirm the exact chat model tag configured in `llm.py` before pulling it.

```powershell
ollama pull llama3.2:1b
ollama pull nomic-embed-text
```

Check installed models:

```powershell
ollama list
```

Ollama's default local service address is:

`http://localhost:11434`

## 7. Configure PostgreSQL

Ensure the PostgreSQL service is running.

### Create the database

Open pgAdmin or a PostgreSQL query tool and execute:

```sql
CREATE DATABASE log_intelligence_db;
```

### Set the database password

The application reads the PostgreSQL password from the `DB_PASSWORD` environment variable. In PowerShell, set it for the current terminal session:

```powershell
$env:DB_PASSWORD = "your_postgresql_password"
```

Replace the placeholder with your actual PostgreSQL password. Do not commit passwords or other secrets to GitHub.

### Create the database tables

From the project root, with the virtual environment activated and `DB_PASSWORD` set, run:

```powershell
python create_tables.py
```

This runs SQLAlchemy's `Base.metadata.create_all()` using the models defined in `models.py`.

The password must be set again in each new PowerShell session before starting the API.

## 8. Start the FastAPI Backend

In a PowerShell terminal opened at the project root:

```powershell
.\.venv\Scripts\Activate.ps1
$env:DB_PASSWORD = "your_postgresql_password"
uvicorn app:app --reload
```

The API is available at:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

Keep this terminal running while using the backend.

## 9. Start the Streamlit Dashboard

Open a second PowerShell terminal at the project root:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run dashboard/dashboard.py
```

Open the local URL printed by Streamlit.

The dashboard includes an overview, incident investigation, and incident history.

## 10. Run Automated Tests

From the project root, with the virtual environment activated, run:

```powershell
python -m pytest
```

The test suite checks project components. Use the test results to confirm the current codebase is working as expected.

## 11. Project Directories

| Directory | Purpose |
|---|---|
| `dashboard/` | Streamlit dashboard |
| `tests/` | Automated tests |
| `docs/` | Project documentation |
| `ingestion/` | Reserved for log ingestion modules |
| `detection/` | Reserved for detection modules |
| `rag/` | Reserved for retrieval modules |
| `investigation/` | Reserved for investigation modules |
| `database/` | Reserved for database modules |
| `.cache/` | Local runtime and vector database data |

Backend Python modules currently remain in the project root to preserve existing imports. The component folders listed as reserved may be empty.

## 12. Security and Operational Notes

- Never commit database passwords, API keys, or other secrets.
- Keep `.venv/`, `.cache/`, `__pycache__/`, and local environment files out of Git.
- Keep PostgreSQL and Ollama running while using the application.
- Verify AI-generated investigation results against original log evidence.
- Use appropriate local data-handling practices when processing confidential logs.
