from abc import ABC, abstractmethod
from backend.providers.base_provider import BaseProvider


class BaseIndexProvider(BaseProvider, ABC):
    def __init__(self, name: str):
        super().__init__(name)

    @abstractmethod
    def bulk_insert(self, documents: list[dict]) -> None:
        """Bulk insert documents."""
        raise NotImplementedError("Subclasses must implement this method")

    @abstractmethod
    def search(self, query_embedding: str, token_size_limit: int) -> list[dict]:
        """Search for documents matching the query."""
        raise NotImplementedError("Subclasses must implement this method")