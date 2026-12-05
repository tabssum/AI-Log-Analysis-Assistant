# Database Design

## AI-Powered Log Intelligence & Incident Investigation Platform



## 1. Overview



The application uses PostgreSQL as its relational database to store incident information and investigation results.



SQLAlchemy is used as the Object Relational Mapper (ORM).



## 2. Database Table



The application currently defines one database table:



**Table Name:** incidents



## 3. Table Structure



| Column | Data Type | Constraint | Description |

|---|---|---|---|

| incident\_id | String(100) | Primary Key, Indexed | Unique incident identifier |

| service | String(100) | NOT NULL | Affected service |

| severity | String(30) | NOT NULL | Incident severity |

| title | String(255) | NOT NULL | Incident title |

| start\_time | String(50) | Nullable | Incident start time |

| end\_time | String(50) | Nullable | Incident end time |

| investigation\_report | Text | Nullable | Investigation findings |

| root\_cause | Text | Nullable | Identified root cause |

| confidence\_level | String(30) | Nullable | Confidence assessment |

| recommendations | JSON | Nullable | Investigation recommendations |

| validation\_result | JSON | Nullable | Validation details |

| created\_at | DateTime | NOT NULL | Record creation timestamp |



## 4. Primary Key



The `incident\_id` column is the primary key.



It uniquely identifies each incident record.



## 5. JSON Columns



The table contains two JSON columns:



- `recommendations`: Stores a list of investigation recommendations.

- `validation\_result`: Stores structured investigation validation information.



These columns allow structured data to be stored without creating separate relational tables.



## 6. Timestamp Management



The `created\_at` column uses a timezone-aware DateTime type.



Its default value is generated using the current UTC timestamp.



## 7. Database Operations



The application supports:



- Creating new incident records.

- Updating existing incident records.

- Retrieving all incidents.

- Retrieving an incident using its ID.

- Storing investigation reports and validation results.



## 8. Incident Persistence Workflow



1\. FastAPI receives an investigation request.

2\. The LangGraph investigation workflow executes.

3\. Investigation results are collected.

4\. The application checks whether the incident ID already exists.

5\. A new record is inserted or the existing record is updated.

6\. The transaction is committed to PostgreSQL.



## 9. Database Technology



- Database: PostgreSQL

- ORM: SQLAlchemy

- Python Database Driver: Psycopg

- Model Definition: `models.py`

- Database Configuration: `database.py`



## 10. Current Design Scope



The current SQLAlchemy model defines a single `incidents` table. No foreign-key relationships or separate relational tables are defined in `models.py`.



ChromaDB is used separately for vector-based log evidence retrieval.


