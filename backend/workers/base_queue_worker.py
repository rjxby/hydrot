import time
import logging
from abc import ABC, abstractmethod
from backend.providers.queue.base_queue_provider import BaseQueueProvider


class BaseQueueWorker(ABC):
    def __init__(self, name: str, input_queue: BaseQueueProvider):
        self.input_queue = input_queue
        self.logger = logging.getLogger(name)
        self.logger.info("%s initialized", name)

    def run(self):
        self.logger.info("Worker started")
        while True:
            messages = self.input_queue.receive_messages(max_messages=5)
            for m in messages:
                self._handle(m)
            time.sleep(2)

    @abstractmethod
    def _handle(self, payload: str):
        """Handle a single message payload. Must be implemented by concrete worker."""
        raise NotImplementedError("Subclasses must implement this method")