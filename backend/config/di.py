from backend.config.settings import get_settings
from backend.providers.embedding.ollama_embedding_provider import OllamaEmbeddingProvider
from backend.providers.index.open_search.opensearch_index_provider import OpenSearchIndexProvider
from backend.providers.inference.base_inference_provider import BaseInferenceProvider
from backend.providers.inference.ollama_inference_provider import OllamaInferenceProvider
from backend.providers.queue.azure_queue_provider import AzureQueueProvider
from backend.providers.storage.azure_storage_provider import AzureStorageProvider
from backend.providers.tokenizer.base_tokenizer_provider import BaseTokenizerProvider
from backend.providers.tokenizer.fixed_tokenizer_provider import FixedTokenizerProvider
from backend.repositories.inference_repository import InferenceRepository
from backend.repositories.job_repository import JobRepository
from backend.services.inference_service import InferenceService
from backend.services.job_service import JobService

settings = get_settings()

def _get_queue_provider(queue_name: str) -> AzureQueueProvider:
    return AzureQueueProvider(
        connection_string=settings.AZURE_QUEUE_CONNECTION_STRING,
        queue_name=queue_name,
    )

def get_job_repository() -> JobRepository:
    return JobRepository(db_path=settings.DATABASE_PATH)

def get_inference_repository() -> InferenceRepository:
    return InferenceRepository(db_path=settings.DATABASE_PATH)

def get_storage_provider() -> AzureStorageProvider:
    return AzureStorageProvider(connection_string=settings.AZURE_STORAGE_CONNECTION_STRING)

def get_tokenizer_provider() -> BaseTokenizerProvider:
    return FixedTokenizerProvider()

def get_embedding_provider() -> OllamaEmbeddingProvider:
    return OllamaEmbeddingProvider(
        base_url=settings.EMBEDDING_BASE_URL,
        model=settings.EMBEDDING_MODEL,
        model_dimension=settings.EMBEDDING_DIM
    )

def get_index_provider() -> OpenSearchIndexProvider:
    return OpenSearchIndexProvider(
        host=settings.SEARCH_HOST,
        port=settings.SEARCH_PORT,
        index_name=settings.SEARCH_INDEX,
        index_dimension=settings.EMBEDDING_DIM
    )

def get_inference_provider() -> BaseInferenceProvider:
    return OllamaInferenceProvider(
        base_url=settings.INFERENCE_BASE_URL,
        timeout_seconds=settings.INFERENCE_TIMEOUT,
        system_prompt=settings.INFERENCE_SYSTEM_PROMPT
    )

def get_job_service() -> JobService:
    repo = get_job_repository()
    return JobService(repository=repo)

def get_inference_service() -> InferenceService:
    repo = get_inference_repository()
    return InferenceService(repository=repo)

def get_submission_queue() -> AzureQueueProvider:
    return _get_queue_provider(settings.JOB_QUEUE)

def get_extraction_queue() -> AzureQueueProvider:
    return _get_queue_provider(settings.EXTRACTION_QUEUE)

def get_chunking_queue() -> AzureQueueProvider:
    return _get_queue_provider(settings.CHUNKING_QUEUE)

def get_embedding_queue() -> AzureQueueProvider:
    return _get_queue_provider(settings.EMBEDDING_QUEUE)

def get_inference_queue() -> AzureQueueProvider:
    return _get_queue_provider(settings.INFERENCE_QUEUE)
