import logging
from backend.config import log
from backend.config.di import get_embedding_provider, get_embedding_queue, get_index_provider, get_job_service, get_storage_provider
from backend.workers.embedding_worker import EmbeddingWorker


if __name__ == "__main__":
    log.setup_logging()

    service = get_job_service()
    input_queue = get_embedding_queue()
    storage_provider = get_storage_provider()
    embedding_provider = get_embedding_provider()
    index_provider = get_index_provider()

    worker = EmbeddingWorker(service, input_queue, storage_provider, embedding_provider, index_provider)
    worker.run()
