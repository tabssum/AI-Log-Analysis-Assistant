# API Documentation

## AI Log Intelligence API



## 1. Overview



The AI Log Intelligence API provides REST endpoints for health monitoring, incident investigation, and retrieving stored incident records.



**Base URL:** `http://localhost:8000`



**API Framework:** FastAPI



**Version:** 1.0.0



## 2. Available Endpoints



| Method | Endpoint | Description |

|---|---|---|

| GET | `/health` | Check API and vector store status |

| POST | `/investigate` | Execute incident investigation |

| GET | `/incidents` | Retrieve all stored incidents |

| GET | `/incidents/{incident\_id}` | Retrieve a specific incident |



## 3. Health Check



**Endpoint:** `GET /health`



Checks whether the API is running and returns the vector store record count.



**Example Response:**



```json

{

&#x20; "status": "healthy",

&#x20; "service": "AI Log Intelligence API",

&#x20; "vector\_store\_count": 100

}

```



The count shown above is illustrative.



## 4. Incident Investigation



**Endpoint:** `POST /investigate`



Starts an AI-powered investigation using normalized log data, retrieved evidence, investigation tools, and the LangGraph workflow.



### Request Body



```json

{

&#x20; "incident\_id": "INC-1001",

&#x20; "service": "payment-service",

&#x20; "severity": "CRITICAL",

&#x20; "title": "Payment service failure",

&#x20; "start\_time": "2026-12-05T10:00:00",

&#x20; "end\_time": "2026-12-05T10:30:00",

&#x20; "source\_id": "existing-chromadb-source-id",

&#x20; "log\_contents": "ERROR Database connection failed"

}

```



### Request Fields



| Field | Type | Description |

|---|---|---|

| incident\_id | String | Unique incident identifier |

| service | String | Affected service name |

| severity | String | Incident severity |

| title | String | Incident title |

| start\_time | String | Incident start time |

| end\_time | String | Incident end time |

| source\_id | String | Existing ChromaDB source ID containing indexed logs |

| log\_contents | String | Raw log contents for investigation tools |



All fields are required. `log\_contents` must contain at least one character.



### Processing Steps



1\. Normalize incoming log contents.

2\. Build incident information.

3\. Prepare the LangGraph investigation state.

4\. Retrieve relevant evidence and execute investigation tools.

5\. Analyze and validate the findings.

6\. Generate the investigation report.

7\. Insert or update the incident record in PostgreSQL.

8\. Return the investigation result.



### Example Response



```json

{

&#x20; "incident\_id": "INC-1001",

&#x20; "service": "payment-service",

&#x20; "status": "completed",

&#x20; "investigation\_report": "Investigation findings...",

&#x20; "root\_cause": "Undetermined",

&#x20; "confidence\_level": "Low",

&#x20; "recommendations": \[],

&#x20; "validation\_result": {},

&#x20; "incident\_timeline": \[],

&#x20; "normalized\_log\_count": 1

}

```



Response values are illustrative.



### Possible Status Values



- `completed`

- `completed\_with\_validation\_issues`



### Error Responses



| HTTP Status | Description |

|---|---|

| 400 | No valid log entries could be parsed |

| 500 | Incident investigation failed |



## 5. Retrieve All Incidents



**Endpoint:** `GET /incidents`



Returns stored incident records ordered by creation date, newest first.



### Response Fields



- incident\_id

- service

- severity

- title

- root\_cause

- confidence\_level

- created\_at



## 6. Retrieve Incident by ID



**Endpoint:** `GET /incidents/{incident\_id}`



Returns the detailed investigation record for the requested incident.



### Response Fields



- incident\_id

- service

- severity

- title

- start\_time

- end\_time

- investigation\_report

- root\_cause

- confidence\_level

- recommendations

- validation\_result

- created\_at



### Error Response



HTTP `404 Not Found` is returned when the requested incident does not exist.



## 7. Database Integration



PostgreSQL stores incident investigation records.



The investigation endpoint performs an upsert-style operation:



- If the incident ID does not exist, a new record is created.

- If the incident ID already exists, its investigation information is updated.



## 8. Vector Database Integration



ChromaDB provides indexed log evidence for retrieval during incident investigation.



**Important:** The `source\_id` submitted to the API must identify an existing indexed source. The current API implementation does not automatically embed and index newly submitted logs.



## 9. API Interactive Documentation



FastAPI automatically provides interactive API documentation.



Open the following URL after starting the application:



`http://localhost:8000/docs`



This interface allows developers to explore endpoints, submit requests, and inspect responses.



## 10. Technology Used



- FastAPI

- Python

- Pydantic

- SQLAlchemy

- PostgreSQL

- ChromaDB

- LangGraph





