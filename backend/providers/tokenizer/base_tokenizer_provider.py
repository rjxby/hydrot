from abc import ABC, abstractmethod
from backend.providers.base_provider import BaseProvider

class BaseTokenizerProvider(BaseProvider, ABC):
    def __init__(self, name: str):
        super().__init__(name)

    @abstractmethod
    def count(self, text: str) -> int:
        """Count tokens in the text."""
        raise NotImplementedError
