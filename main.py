import os
import uuid
import datetime

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from contextlib import asynccontextmanager

from database import init_db, create_job, get_job, get_all_jobs
from worker import run_analysis_task

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables on startup
    init_db()
    yield
    # Clean up (if needed)

app = FastAPI(title="Financial Document Analyzer", lifespan=lifespan)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Financial Document Analyzer API is running"}

@app.post("/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights")
):
    """Analyze financial document async and return a job ID"""
    
    job_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{job_id}.pdf"
    
    try:
        # Ensure data directory exists
        os.makedirs("data", exist_ok=True)
        
        # Save uploaded file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Validate query
        if not query or query.strip() == "":
            query = "Analyze this financial document for investment insights"
            
        # 1. Create DB Record
        create_job(job_id=job_id, query=query.strip(), filename=file.filename)
        
        # 2. Dispatch Celery Task
        run_analysis_task.delay(job_id, query.strip(), file_path)
        
        return {
            "status": "pending",
            "job_id": job_id,
            "message": f"Analysis started in background. Polling endpoint: /result/{job_id}"
        }
        
    except Exception as e:
        # If something fails before dispatching, clean up file
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass
        raise HTTPException(status_code=500, detail=f"Error initiating analysis: {str(e)}")

@app.get("/result/{job_id}")
async def get_analysis_result(job_id: str):
    """Poll for the result of an analysis job"""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    return job

@app.get("/history")
async def get_history(limit: int = 20):
    """Get recent analysis jobs"""
    jobs = get_all_jobs(limit=limit)
    return {"history": jobs}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)