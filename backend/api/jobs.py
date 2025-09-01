import logging
from fastapi import APIRouter, Depends
from backend.config.di import get_job_service, get_submission_queue
from backend.services.job_service import JobService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/jobs", tags=["jobs"])

@router.post("/")
def submit_job(source_container: str, service: JobService = Depends(get_job_service), submission_queue=Depends(get_submission_queue)):
    job = service.submit_job(source_container)
    submission_queue.send_message(job.to_json())
    return job.id
