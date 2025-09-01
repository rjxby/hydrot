from backend.models.inference import Inference
from backend.providers.embedding.base_embedding_provider import BaseEmbeddingProvider
from backend.providers.index.base_index_provider import BaseIndexProvider
from backend.providers.inference.base_inference_provider import BaseInferenceProvider
from backend.providers.queue.base_queue_provider import BaseQueueProvider
from backend.providers.tokenizer.base_tokenizer_provider import BaseTokenizerProvider
from backend.services.inference_service import InferenceService
from backend.workers.base_queue_worker import BaseQueueWorker


SUPPORTED_MODELS = [{"name": "gemma3:270m", "context_size": 32000}, {"name": "gpt-oss:20b", "context_size": 131072}]

# Proportion of the context size to actually use, leaving some room for the model's own tokens
# IMPORTANT: Current chunking/embedding strategy do not use tokenizer linked to specific model and includes only approximate token counts
CONTEXT_TARGET_CAPACITY_PROPORTION = 0.3


class InferenceWorker(BaseQueueWorker):
    def __init__(self, service: InferenceService, input_queue: BaseQueueProvider, tokenizer_provider: BaseTokenizerProvider, embedding_provider: BaseEmbeddingProvider, index_provider: BaseIndexProvider, inference_provider: BaseInferenceProvider):
        super().__init__(self.__class__.__name__, input_queue)
        self.service = service
        self.tokenizer_provider = tokenizer_provider
        self.embedding_provider = embedding_provider
        self.index_provider = index_provider
        self.inference_provider = inference_provider

    def _handle(self, inference_payload: str):
        try:
            self.logger.info(f"Processing inference request {inference_payload}")
            inference = Inference.from_json(inference_payload)

            target_context_size = self._calculate_context_size(inference.model, inference.query)
            self.logger.info(f"Searching context for query: {inference.query}, with context size: {target_context_size}")

            query_embedding = self.embedding_provider.embed(inference.query)
            self.logger.debug(f"Query embedding: {query_embedding}")

            context = self.index_provider.search(query_embedding, target_context_size)
            self.logger.info(f"Retrieved context: {context}")

            inference.answer = self.inference_provider.generate(inference.query, inference.model, context)
            self.service.succeed_inference(inference)
        except Exception as e:
            self.logger.exception(f"Failed to process inference request {inference_payload}")
            self.service.fail_inference(inference_payload, str(e))

    def _calculate_context_size(self, model: str, query: str) -> int:
        model_info = next((m for m in SUPPORTED_MODELS if m["name"] == model), None)
        if not model_info:
            raise ValueError(f"Unsupported model: {model}")
        context_size = model_info["context_size"]
        query_token_count = self.tokenizer_provider.count(query)
        target_context_size = int((context_size - query_token_count) * CONTEXT_TARGET_CAPACITY_PROPORTION)
        return target_context_size
