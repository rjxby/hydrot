from backend.config import log
from backend.config.di import get_embedding_provider, get_index_provider, get_inference_provider, get_inference_queue, get_inference_service, get_tokenizer_provider
from backend.workers.inference_worker import InferenceWorker


if __name__ == "__main__":
    log.setup_logging()

    service = get_inference_service()
    input_queue = get_inference_queue()
    tokenizer_provider = get_tokenizer_provider()
    embedding_provider = get_embedding_provider()
    index_provider = get_index_provider()
    inference_provider = get_inference_provider()

    worker = InferenceWorker(service, input_queue, tokenizer_provider, embedding_provider, index_provider, inference_provider)
    worker.run()
