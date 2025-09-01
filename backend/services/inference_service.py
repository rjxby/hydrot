import logging
from backend.models.inference import Inference
from backend.repositories.job_repository import JobRepository

logger = logging.getLogger(__name__)

class InferenceService:
    def __init__(self, repository: JobRepository):
        self.repository = repository

    def start_inference(self, user_query: str, target_model: str) -> Inference:
        inference = Inference(query=user_query, model=target_model)
        self.repository.save(inference)
        logger.info("Inference %s submitted", inference.id)
        return inference

    def succeed_inference(self, inference: Inference) -> Inference:
        inference.mark_completed()
        self.repository.save(inference)
        logger.info("Inference %s completed successfully", inference.id)
        return inference

    def fail_inference(self, inference: Inference, error: str) -> Inference:
        inference.mark_failed(error)
        self.repository.save(inference)
        logger.error("Inference %s failed: %s", inference.id, error)
        return inference

    def cancel_inference(self, inference: Inference) -> Inference:
        inference.mark_cancelled()
        self.repository.save(inference)
        logger.info("Inference %s cancelled", inference.id)
        return inference

    def get_inference(self, inference_id: str) -> Inference:
        return self.repository.get(inference_id)
