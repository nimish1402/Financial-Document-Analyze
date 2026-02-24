"""
database.py — SQLAlchemy + Neon PostgreSQL schema and CRUD helpers.
Tables:
  - analysis_jobs: tracks every job submitted via POST /analyze
"""
import os
from datetime import datetime, timezone
from dotenv import load_dotenv

from sqlalchemy import (
    Column, String, Text, DateTime, create_engine, text
)
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./financial_analyzer.db")

# Create engine — handles both Postgres and SQLite
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False} # Needed for SQLite concurrency
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        connect_args={"connect_timeout": 10}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ──────────────────────────────────────────────
#  ORM Model
# ──────────────────────────────────────────────

class AnalysisJob(Base):
    """Stores every analysis job — its status, result, and metadata."""
    __tablename__ = "analysis_jobs"

    job_id       = Column(String(36),  primary_key=True, index=True)
    status       = Column(String(20),  nullable=False, default="pending")   # pending | processing | completed | failed
    filename     = Column(String(255), nullable=True)
    query        = Column(Text,        nullable=False)
    result       = Column(Text,        nullable=True)   # Populated on completion
    error        = Column(Text,        nullable=True)   # Populated on failure
    created_at   = Column(DateTime,    default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime,    nullable=True)


def init_db():
    """Create all tables if they don't exist. Call once on startup."""
    Base.metadata.create_all(bind=engine)


# ──────────────────────────────────────────────
#  CRUD Helpers
# ──────────────────────────────────────────────

def create_job(job_id: str, query: str, filename: str) -> AnalysisJob:
    """Insert a new job with status=pending."""
    db = SessionLocal()
    try:
        job = AnalysisJob(
            job_id=job_id,
            status="pending",
            query=query,
            filename=filename
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job
    finally:
        db.close()


def update_job_status(job_id: str, status: str):
    """Update only the status field (e.g., pending → processing)."""
    db = SessionLocal()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
        if job:
            job.status = status
            db.commit()
    finally:
        db.close()


def update_job_result(job_id: str, result: str):
    """Mark job completed and store the analysis result."""
    db = SessionLocal()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
        if job:
            job.status = "completed"
            job.result = result
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()


def update_job_error(job_id: str, error: str):
    """Mark job failed and store the error message."""
    db = SessionLocal()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
        if job:
            job.status = "failed"
            job.error = error
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()


def get_job(job_id: str) -> dict | None:
    """Fetch a single job as a dictionary by job_id."""
    db = SessionLocal()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
        if not job:
            return None
        return {
            "job_id":       job.job_id,
            "status":       job.status,
            "filename":     job.filename,
            "query":        job.query,
            "result":       job.result,
            "error":        job.error,
            "created_at":   job.created_at.isoformat() if job.created_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        }
    finally:
        db.close()


def get_all_jobs(limit: int = 20) -> list[dict]:
    """Return the most recent N jobs (for the /history endpoint)."""
    db = SessionLocal()
    try:
        jobs = (
            db.query(AnalysisJob)
            .order_by(AnalysisJob.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "job_id":       j.job_id,
                "status":       j.status,
                "filename":     j.filename,
                "query":        j.query,
                "created_at":   j.created_at.isoformat() if j.created_at else None,
                "completed_at": j.completed_at.isoformat() if j.completed_at else None,
            }
            for j in jobs
        ]
    finally:
        db.close()
