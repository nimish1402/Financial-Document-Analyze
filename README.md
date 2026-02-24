# Financial Document Analyzer 2.0 (Async + Persistent)

This repository contains a production-grade, asynchronous CrewAI financial document analyzer. The application leverages advanced prompt engineering, custom agents, a FastAPI backend, Celery task queues, and persistent database storage to ingest financial PDFs and return accurate, professional investment and risk assessments.

---

## 🏗️ Architecture V2 Highlights (Current)

The application has been upgraded from a blocking, synchronous model to a fully decoupled, asynchronous system:

1. **Celery Worker & Redis Broker**: Large, multi-page PDFs can take 30-60 seconds to process. Instead of holding open the HTTP connection, `POST /analyze` now instantly returns a `job_id`. A separate Celery background worker picks up the heavy CrewAI inference task reliably.
2. **Database Persistence**: Implemented an SQLAlchemy database layer. It comes with a default, zero-setup local SQLite fallback (`financial_analyzer.db`), but scales easily to production Neon PostgreSQL by assigning a `DATABASE_URL` in the environment files.
3. **Groq API Fallback**: Added robust native support for the Groq API (`llama-3.3-70b-versatile`). If an `OPENAI_API_KEY` isn't provided, the system intelligently defaults to blazing-fast LPU inference via the `GROQ_API_KEY`.
4. **New API Structure**: 
   - `POST /analyze` -> Dispatches job silently
   - `GET /result/{job_id}` -> Polls DB for status (`pending`, `processing`, `completed`)
   - `GET /history` -> Retrieves recent queries

---

## 🔎 Phase 1: Core Bugs & Fixing Determinism

1. **Undefined Variables and Imports**: The initial codebase used undeclared packages like `Pdf`. *Fix*: Integrated `langchain-openai` for robust LLM initialization and `pypdf` for reliable PDF processing.
2. **Infinite Loops and Non-deterministic Code**: Iterative string-replacement logic in `tools.py` was flawed, causing infinite loops. *Fix*: Substituted with Python's built-in, optimized `str.replace()`.
3. **Improper Tool Assignments**: Custom classes were declared without the CrewAI `@tool` decorator. *Fix*: Refactored `tools.py` using the correct `@tool` & `BaseTool` syntax.
4. **Architectural Bottleneck**: All processing tasks were previously assigned to a single agent. *Fix*: Restructured `task.py` and `main.py` so that tasks are correctly mapped to their respective domain-expert agents.

---

## ✨ Prompt & AI Improvements

- **Role Clarity & Constraints**: Removed hallucination-prone instructions from agents' Backstories. The agents are tightly constrained to act as fiduciaries, risk professionals, and compliance officers.
- **Data Grounding**: Added `{file_path}` bindings directly to all tasks so that the agents restrict logic strictly to the provided document instead of conjecturing hypothetical risk scenarios.

---

## 🚀 Setup & Execution

### Prerequisites
1. Python 3.10+
2. **Redis**: You must have a local Redis server running on port 6379, or provide a cloud `REDIS_URL`.
3. Set your API Keys in the `.env` file (See `.env.example`).

### Installation
```bash
pip install -r requirements.txt
```

### Running the Stack (3 Terminals Required)

**Terminal 1 (Redis):**
Ensure Redis is running (e.g., via WSL/Docker or as a background service).

**Terminal 2 (Celery Worker):**
Start the background task processor. *(Note: use `--pool=solo` on Windows)*
```bash
celery -A worker worker --loglevel=info --pool=solo
```

**Terminal 3 (FastAPI Server):**
Start the main API handler:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🧪 Testing Steps

1. Start all 3 components above.
2. Ensure you have a valid Financial PDF (e.g., an annual report) ready.
3. Send a POST request to dispatch the job:
```bash
curl -X POST "http://localhost:8000/analyze" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@your_financial_document.pdf" \
     -F "query=Extract the revenue trends and provide an assessment."
```
4. Copy the `{job_id}` returned in the payload.
5. Poll the database for the results:
```bash
curl -X GET "http://localhost:8000/result/YOUR_JOB_ID_HERE"
```

---

## 🔮 Future Improvements

1. **Memory & Vector Databases**: Currently, the system reads the entire PDF as a string. Integrating a Vector DB (like Weaviate or Chroma) with chunked embeddings would allow processing of massive 200+ page datasets by letting agents perform targeted RAG searches.
2. **Parallel Task Execution**: The current setup uses sequential flow (`verification` -> `analysis` -> `risk`). Sub-tasks like Risk Assessment and Investment Advice could be executed in parallel *after* the parsing phase to reduce latency.
3. **Structured Outputs (Pydantic)**: Enforce the final Groq/OpenAI output structure to be strictly JSON utilizing Pydantic constraints for easier UI consumption.
