"""
worker.py — Celery task definitions.

Start the worker with:
    celery -A worker worker --loglevel=info --concurrency=2

Broker: Redis (set REDIS_URL in .env)
"""
import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# ──────────────────────────────────────────────
#  Celery app configuration
# ──────────────────────────────────────────────
celery_app = Celery(
    "financial_analyzer",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,           # Only acknowledge after task completes (safer)
    worker_prefetch_multiplier=1,  # Process one task at a time per worker thread
)


# ──────────────────────────────────────────────
#  The main analysis task
# ──────────────────────────────────────────────

@celery_app.task(
    name="worker.run_analysis_task",
    bind=True,
    max_retries=1,
    acks_late=True
)
def run_analysis_task(self, job_id: str, query: str, file_path: str):
    """
    Background task that:
      1. Marks the DB job as 'processing'
      2. Runs the full CrewAI pipeline
      3. Stores the result (or error) back to the DB
      4. Cleans up the temporary PDF file
    """
    from database import update_job_status, update_job_result, update_job_error

    # Import here to avoid circular imports at module level
    from crewai import Crew, Process
    from agents import financial_analyst, verifier, investment_advisor, risk_assessor
    from task import analyze_financial_document, investment_analysis, risk_assessment, verification

    update_job_status(job_id, "processing")

    try:
        financial_crew = Crew(
            agents=[verifier, financial_analyst, investment_advisor, risk_assessor],
            tasks=[verification, analyze_financial_document, investment_analysis, risk_assessment],
            process=Process.sequential,
            verbose=True
        )

        result = financial_crew.kickoff(inputs={"query": query, "file_path": file_path})
        update_job_result(job_id, str(result))

    except Exception as exc:
        update_job_error(job_id, str(exc))
        # Retry once after 10 seconds on unexpected errors
        raise self.retry(exc=exc, countdown=10)

    finally:
        # Always clean up the temporary PDF regardless of success/failure
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass
