# Data Flow Architecture

## 1. Overview
This document describes how log data moves through the AI-Powered Log Intelligence platform.

## 2. Log Processing Flow
1. Log data is received from available sources.
2. The format detector identifies the log format.
3. Parsers process supported formats such as JSON and Syslog.
4. Multiline processing groups related log lines.
5. Log normalization converts events into a consistent structure.
6. Detection modules identify potential anomalies.
7. Incident correlation identifies related events.

## 3. RAG Indexing Flow
1. Processed logs are divided into chunks.
2. The embedding model converts chunks into vectors.
3. Chunks and metadata are stored in ChromaDB.

## 4. Investigation Flow
1. The user submits an investigation request.
2. FastAPI receives the request.
3. LangGraph starts the investigation workflow.
4. Relevant evidence is retrieved from ChromaDB.
5. Investigation tools analyze the available evidence.
6. Findings are validated.
7. A structured report is generated and saved in PostgreSQL.
8. Streamlit displays the investigation result.

## 5. Storage
- ChromaDB: vectorized log chunks and metadata.
- PostgreSQL: incident investigation records and reports.

## 6. Implementation Note
The current API does not automatically embed and index newly submitted logs into ChromaDB. RAG retrieval uses previously indexed sources.
