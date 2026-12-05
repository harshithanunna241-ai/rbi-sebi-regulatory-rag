\# RBI \& SEBI Regulatory RAG Assistant



An AI-powered Regulatory Research and Document Intelligence Platform for RBI (Reserve Bank of India) and SEBI (Securities and Exchange Board of India) regulatory documents.



\## 1. Project Overview



The RBI \& SEBI Regulatory RAG Assistant is an intelligent regulatory research platform designed to help users explore regulatory documents, retrieve relevant information and ask questions using Retrieval-Augmented Generation (RAG).



The system combines document ingestion, text processing, semantic search, vector-based retrieval and Large Language Models (LLMs) to provide context-based answers from regulatory documents.



It also provides regulatory lifecycle tracking, policy impact analysis, RSS feed monitoring, retrieval evaluation and deployment readiness monitoring.



\*\*Project Type:\*\* Artificial Intelligence / Generative AI / RAG  

\*\*Domain:\*\* Financial Regulatory Intelligence  

\*\*Regulators Covered:\*\* RBI and SEBI  

\*\*Project Status:\*\* Research and Development Prototype



\## 2. Key Features



\### AI Regulatory Assistant

\- Ask questions about RBI and SEBI regulatory documents.

\- Retrieve relevant document information using semantic search.

\- Generate context-based answers using an LLM.

\- Support regulator-specific document retrieval.



\### Document Explorer

\- Explore ingested regulatory documents.

\- Access document metadata and available information.



\### Regulatory Lifecycle Tracking

\- Create and manage regulatory lifecycle records.

\- Track regulatory status and related information.

\- View lifecycle summaries.



\### Policy Impact Analysis

\- Dedicated interface for policy impact review.

\- Supports regulatory research workflows.



\### Alerts \& Monitoring

\- RBI and SEBI RSS feed ingestion.

\- Feed monitoring and status tracking.

\- Discovered, duplicate and filtered document counts.

\- Manual feed-check functionality.



\### Evaluation \& Deployment

\- Document-level retrieval evaluation.

\- Precision@K, Recall@K and Mean Reciprocal Rank (MRR).

\- Evaluation report API.

\- Deployment readiness checks.



\## 3. System Architecture



The project follows a Retrieval-Augmented Generation architecture.



```text

RBI / SEBI Regulatory Sources

&#x20;            |

&#x20;            v

&#x20;     Document Ingestion

&#x20;            |

&#x20;            v

&#x20;      Text Processing

&#x20;            |

&#x20;            v

&#x20;      Text Chunking

&#x20;            |

&#x20;            v

&#x20;       Embeddings

&#x20;            |

&#x20;            v

&#x20;     Semantic Retrieval

&#x20;            |

&#x20;            v

&#x20;      Context Selection

&#x20;            |

&#x20;            v

&#x20;       LLM Generation

&#x20;            |

&#x20;            v

&#x20;      Generated Answer

&#x20;            |

&#x20;            v

&#x20;       React Frontend

```



Additional modules support regulatory lifecycle management, policy impact review, RSS monitoring, evaluation and deployment readiness.



\## 4. Technology Stack



| Category | Technologies |

|---|---|

| Programming Language | Python, JavaScript |

| Backend | FastAPI |

| Frontend | React.js, Vite |

| Database | SQLite |

| AI Architecture | Retrieval-Augmented Generation |

| Language Model | Ollama |

| LLM Model | Qwen 2.5 3B |

| Embeddings | Sentence Transformers |

| Semantic Retrieval | Embedding-based semantic search |

| API Testing | FastAPI Swagger UI |

| Version Control | Git and GitHub |



\## 5. Project Structure



```text

regulatory-rag/

|

├── app/

│   ├── ingestion/

│   │   ├── database.py

│   │   ├── rss\_poller.py

│   │   └── monitoring.py

│   |

│   ├── processing/

│   │   ├── rag\_pipeline.py

│   │   └── llm\_answer.py

│   |

│   └── evaluation/

│       └── retrieval\_evaluator.py

|

├── backend/

│   ├── main.py

│   └── evaluation.py

|

├── frontend/

│   └── src/

│       ├── App.jsx

│       └── App.css

|

├── data/

│   ├── raw/

│   ├── evaluation/

│   └── regulatory.db

|

├── README.md

└── requirements.txt

```



\*Note: This is a simplified representation. Refer to the actual project directory for the complete structure.\*



\## 6. Installation and Setup



\### Prerequisites



\- Python 3.10 or compatible version

\- Node.js and npm

\- Ollama

\- Git



\### Step 1: Clone the repository



```bash

git clone YOUR\_GITHUB\_REPOSITORY\_URL

cd regulatory-rag

```



Replace the placeholder with your actual GitHub repository URL.



\### Step 2: Create a virtual environment



```bash

python -m venv venv

```



Activate it on Windows:



```bash

venv\\Scripts\\activate

```



\### Step 3: Install Python dependencies



```bash

python -m pip install -r requirements.txt

```



\### Step 4: Configure Ollama



Install Ollama and pull the required model:



```bash

ollama pull qwen2.5:3b

```



Ensure the Ollama service is running before testing answer generation.



\### Step 5: Run the RAG ingestion pipeline



```bash

python -m app.processing.rag\_pipeline

```



Ensure the required regulatory source documents and configuration are available.



\## 7. Running the Application



The backend and frontend run in separate terminals.



\### Backend



From the project root:



```bash

python -m uvicorn backend.main:app --reload --port 8000

```



Backend URL:



http://127.0.0.1:8000



\### API Documentation



FastAPI Swagger documentation:



http://127.0.0.1:8000/docs



\### Frontend



Open another terminal:



```bash

cd frontend

npm install

npm run dev

```



Frontend URL:



http://localhost:5173/



\## 8. API Endpoints



| Method | Endpoint | Description |

|---|---|---|

| GET | `/health` | Backend health check |

| POST | `/api/ask` | Ask regulatory questions |

| GET | `/api/documents` | Retrieve document information |

| GET | `/api/lifecycle` | Retrieve lifecycle records |

| POST | `/api/lifecycle` | Create lifecycle records |

| GET | `/api/lifecycle/summary` | Lifecycle summary |

| GET | `/api/monitoring/status` | RSS feed monitoring status |

| GET | `/api/monitoring/summary` | Monitoring summary |

| POST | `/api/monitoring/check` | Trigger a manual monitoring check |

| GET | `/api/evaluation/report` | Retrieve evaluation report |

| POST | `/api/evaluation/run` | Run retrieval evaluation |

| GET | `/api/deployment/readiness` | Check deployment readiness |



For the complete API specification, visit `/docs` while the backend is running.



\## 9. Retrieval Evaluation Results



The project includes a document-level retrieval evaluation module to measure how effectively relevant regulatory documents are retrieved.



\### Current Evaluation Results



| Metric | Result |

|---|---:|

| Dataset Chunks | 9 |

| Test Cases | 5 |

| Top-K | 5 |

| Mean Precision@5 | 0.5333 |

| Mean Recall@5 | 1.0000 |

| Mean Reciprocal Rank | 1.0000 |



\### Evaluation Metrics



\- \*\*Precision@K:\*\* Measures the proportion of retrieved documents that are relevant.

\- \*\*Recall@K:\*\* Measures how many expected relevant documents were retrieved.

\- \*\*MRR:\*\* Measures how highly the first relevant document is ranked.



These results represent an initial evaluation on a small test dataset and should not be interpreted as production-level performance.



\## 10. Alerts and Monitoring



The monitoring module supports manual RSS feed checks for RBI and SEBI.



It records:

\- Feed processing status.

\- Number of newly discovered documents.

\- Duplicate document counts.

\- Filtered document counts.

\- Last check timestamps.



Scheduled polling and end-to-end notification delivery are not claimed as verified features.



\## 11. Limitations



\- The current evaluation dataset is small.

\- Retrieval metrics require further testing with a larger and more diverse regulatory dataset.

\- Answer quality depends on source document coverage and retrieval quality.

\- Automated scheduled monitoring and notification delivery require further implementation and validation.

\- Deployment readiness checks do not constitute production deployment certification.

\- The platform is not an official RBI or SEBI service.



\## 12. Future Enhancements



\- Expand regulatory document coverage.

\- Improve semantic retrieval and ranking.

\- Add larger evaluation datasets.

\- Implement scheduled RSS monitoring.

\- Integrate end-to-end alert notifications.

\- Improve document version tracking.

\- Add authentication and role-based access control.

\- Deploy the application to a cloud environment.

\- Conduct comprehensive integration and performance testing.



\## 13. Disclaimer



This project is developed for educational, research and demonstration purposes.



It is not an official RBI or SEBI platform and does not provide legal, financial or regulatory advice.



Generated responses should always be verified against the original regulatory documents and official publications.



The system must not be used as the sole basis for regulatory compliance decisions.



\## 14. Author



\*\*Harshitha Nunna\*\*



B.Tech – Computer Science and Engineering



GitHub: https://github.com/harshithanunna241-ai



\---



\*\*RBI \& SEBI Regulatory RAG Assistant\*\*  

\*Bringing AI-powered intelligence to regulatory document research.\*



