from abc import abstractmethod
from backend.providers.queue.base_queue_provider import BaseQueueProvider
from backend.services.job_service import JobService
from backend.models.job import Job
from backend.workers.base_queue_worker import BaseQueueWorker

class BaseJobWorker(BaseQueueWorker):
    def __init__(self, name: str, service: JobService, input_queue: BaseQueueProvider, output_queue: BaseQueueProvider = None):
        super().__init__(name, input_queue)
        self.service = service
        self.output_queue = output_queue

    def _handle(self, payload: str):
        try:
            job = Job.from_json(payload)
            self._handle_job(job)
        except Exception as e:
            self.service.fail_job(job, str(e))
            self.logger.exception(f"Error handling job: {e}")

    @abstractmethod
    def _handle_job(self, job: Job):
        """Handle a single job. Must be implemented by concrete worker."""
        raise NotImplementedError("Subclasses must implement this method")
