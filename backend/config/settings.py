from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    DATABASE_PATH: str = "sqlite:///data/records.db"

    # Azure Storage
    AZURE_STORAGE_CONNECTION_STRING: str

    # Azure Service Bus / Queues
    AZURE_QUEUE_CONNECTION_STRING: str
    EXTRACTION_QUEUE: str = "job-extraction"
    CHUNKING_QUEUE: str = "job-chunking"
    EMBEDDING_QUEUE: str = "job-embedding"
    JOB_QUEUE: str = "job-submission"

    # Ollama Embedding
    EMBEDDING_BASE_URL: str = "http://ollama:11434"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIM: int = 256

    # Open Search
    SEARCH_HOST: str = "opensearch"
    SEARCH_PORT: int = 9200
    SEARCH_INDEX: str = "chunks-index"

    # Ollama Inference
    INFERENCE_QUEUE: str = "job-inference"
    INFERENCE_BASE_URL: str = "http://ollama:11434"
    INFERENCE_TIMEOUT: int = 60
    INFERENCE_SYSTEM_PROMPT: str = "You are a helpful assistant."

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    """Singleton settings loader with caching."""
    return Settings()
