from abc import ABC, abstractmethod
from typing import List

from backend.providers.base_provider import BaseProvider


class BaseQueueProvider(BaseProvider, ABC):
    def __init__(self, name: str):
        super().__init__(name)

    @abstractmethod
    def send_message(self, message: str) -> None:
        """Send a single message to the queue."""
        raise NotImplementedError("Subclasses must implement this method")

    @abstractmethod
    def receive_messages(self, max_messages: int = 1) -> List[str]:
        """Receive up to max_messages from the queue."""
        raise NotImplementedError("Subclasses must implement this method")
