from abc import ABC, abstractmethod
from typing import Optional
from backend.providers.base_provider import BaseProvider


class BaseInferenceProvider(BaseProvider, ABC):
    def __init__(self, name: str):
        super().__init__(name)

    @abstractmethod
    def generate(self, query: str, model: str, context: Optional[list[dict]] = None) -> str:
        """Generate an inference from a text."""
        raise NotImplementedError("Subclasses must implement this method")
