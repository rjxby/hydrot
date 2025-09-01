from backend.config import log
from backend.config.di import get_chunking_queue, get_extraction_queue, get_job_service, get_storage_provider
from backend.workers.extraction_worker import ExtractionWorker


if __name__ == "__main__":
    log.setup_logging()

    service = get_job_service()
    storage_provider = get_storage_provider()
    input_queue = get_extraction_queue()
    output_queue = get_chunking_queue()

    worker = ExtractionWorker(service, input_queue, output_queue, storage_provider)
    worker.run()
