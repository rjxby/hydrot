import logging
from backend.models.job import Job, JobStep
from backend.repositories.job_repository import JobRepository

logger = logging.getLogger(__name__)

class JobService:
    def __init__(self, repository: JobRepository):
        self.repository = repository

    def submit_job(self, source_container: str) -> Job:
        job = Job(source_container=source_container)
        self.repository.save(job)
        logger.info("Job %s submitted", job.id)
        return job

    def start_step(self, job: Job, step: JobStep) -> Job:
        job.mark_running(step)
        self.repository.save(job)
        logger.info("Job %s started step %s", job.id, step)
        return job

    def complete_step(self, job: Job, step: JobStep) -> Job:
        job.mark_completed()
        self.repository.save(job)
        logger.info("Job %s completed step %s", job.id, step)
        return job

    def fail_job(self, job: Job, error: str) -> Job:
        job.mark_failed(error)
        self.repository.save(job)
        logger.error("Job %s failed: %s", job.id, error)
        return job

    def get_job(self, job_id: str) -> Job:
        return self.repository.get(job_id)
