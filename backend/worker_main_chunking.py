from backend.config import log
from backend.config.di import get_chunking_queue, get_embedding_queue, get_job_service, get_storage_provider, get_tokenizer_provider
from backend.workers.chunking_worker import ChunkingWorker


if __name__ == "__main__":
    log.setup_logging()

    service = get_job_service()
    tokenizer_provider = get_tokenizer_provider()
    storage_provider = get_storage_provider()
    input_queue = get_chunking_queue()
    output_queue = get_embedding_queue()

    worker = ChunkingWorker(service, input_queue, output_queue, storage_provider, tokenizer_provider)
    worker.run()
