from dataclasses import asdict, dataclass, field
from enum import Enum
from datetime import datetime, UTC
import json
from typing import Optional
import uuid


class InferenceStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class Inference:
    query: str
    model: str

    id: str = field(default_factory=lambda: str(uuid.uuid4()).replace("-", ""))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    status: InferenceStatus = InferenceStatus.PENDING

    answer: Optional[str] = None

    error: Optional[str] = None

    def is_running(self) -> bool:
        return self.status != InferenceStatus.COMPLETED and self.status != InferenceStatus.FAILED

    def mark_running(self):
        self.status = InferenceStatus.RUNNING
        self.updated_at = datetime.now(UTC)

    def mark_completed(self):
        self.status = InferenceStatus.COMPLETED
        self.updated_at = datetime.now(UTC)

    def mark_failed(self, error: str):
        self.status = InferenceStatus.FAILED
        self.error = error
        self.updated_at = datetime.now(UTC)

    def mark_cancelled(self):
        self.status = InferenceStatus.CANCELLED
        self.updated_at = datetime.now(UTC)

    def to_json(self) -> str:
            return json.dumps(asdict(self), default=str)

    @classmethod
    def from_json(cls, json_str: str) -> "Inference":
        data = json.loads(json_str)
        return cls(**data)
