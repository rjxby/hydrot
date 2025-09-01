from abc import ABC, abstractmethod
import math
from backend.providers.base_provider import BaseProvider


class BaseEmbeddingProvider(BaseProvider, ABC):
    def __init__(self, name: str):
        super().__init__(name)

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        """Embed a text."""
        raise NotImplementedError("Subclasses must implement this method")

    def _l2_norm(self, vec: list[float]) -> list[float]:
        s = 0.0
        for v in vec:
            s += v * v
        if s == 0.0:
            return vec
        norm = math.sqrt(s)
        return [v / norm for v in vec]
