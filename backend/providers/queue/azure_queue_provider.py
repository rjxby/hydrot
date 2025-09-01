import logging
from typing import List, Optional
from azure.storage.queue import QueueClient
from backend.providers.queue.base_queue_provider import BaseQueueProvider

class AzureQueueProvider(BaseQueueProvider):
    def __init__(self, connection_string: str, queue_name: str):
        super().__init__(self.__class__.__name__)
        self.connection_string = connection_string
        self.queue_name = queue_name
        self.client = QueueClient.from_connection_string(conn_str=connection_string, queue_name=queue_name, logging_enable=False)

        # Silence Azure SDK logs
        azure_http_logger = logging.getLogger("azure.core.pipeline.policies.http_logging_policy")
        azure_http_logger.setLevel(logging.WARNING)

        self.logger.info("AzureQueueProvider ready for queue '%s'", queue_name)

    def send_message(self, message: str) -> None:
        """Send a single message to the queue."""
        self.logger.debug("Sending message to queue '%s': %s", self.queue_name, message)
        try:
            self.client.send_message(message)
            self.logger.info("Message sent successfully to queue '%s'", self.queue_name)
        except Exception as e:
            self.logger.error("Failed to send message to queue '%s': %s", self.queue_name, str(e), exc_info=True)
            raise

    def receive_messages(self, max_messages: int = 1, timeout: Optional[int] = 5) -> List[str]:
        """Receive up to max_messages from the queue."""
        self.logger.debug("Receiving up to %d messages from queue '%s'", max_messages, self.queue_name)
        messages_content = []
        try:
            received_msgs = self.client.receive_messages(messages_per_page=max_messages, visibility_timeout=timeout)

            for msg_batch in received_msgs.by_page():
                for msg in msg_batch:
                    messages_content.append(msg.content)
                    self.logger.debug("Received message: %s", msg.content)
                    self.client.delete_message(msg)

            self.logger.debug("Received %d messages from queue '%s'", len(messages_content), self.queue_name)
            return messages_content
        except Exception as e:
            self.logger.error("Failed to receive messages from queue '%s': %s", self.queue_name, str(e), exc_info=True)
            raise
