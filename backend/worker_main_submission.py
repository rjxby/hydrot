from backend.config import log
from backend.config.di import get_extraction_queue, get_job_service, get_submission_queue
from backend.workers.submission_worker import SubmissionWorker


if __name__ == "__main__":
    log.setup_logging()

    service = get_job_service()
    input_queue = get_submission_queue()
    output_queue = get_extraction_queue()

    worker = SubmissionWorker(service, input_queue, output_queue)
    worker.run()
