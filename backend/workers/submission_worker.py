from backend.models.job import Job
from backend.providers.queue.base_queue_provider import BaseQueueProvider
from backend.services.job_service import JobService
from backend.workers.base_job_worker import BaseJobWorker


class SubmissionWorker(BaseJobWorker):
    def __init__(self, service: JobService, input_queue: BaseQueueProvider, output_queue: BaseQueueProvider):
        super().__init__(self.__class__.__name__, service, input_queue, output_queue)

    def _handle_job(self, job: Job):
        self.logger.info(f"Processing job {job.id}")

        self.output_queue.send_message(job.to_json())
