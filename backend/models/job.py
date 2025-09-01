from dataclasses import asdict, dataclass, field
from enum import Enum
from datetime import datetime, UTC
import json
from typing import Optional, Dict, Any
import uuid


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class JobStep(str, Enum):
    EXTRACTION = "extraction"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"


STEP_ORDER = [JobStep.EXTRACTION, JobStep.CHUNKING, JobStep.EMBEDDING]


@dataclass
class Job:
    source_container: str

    id: str = field(default_factory=lambda: str(uuid.uuid4()).replace("-", ""))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    status: JobStatus = JobStatus.PENDING
    current_step: Optional[JobStep] = None

    extracted_data_container_name: Optional[str] = None
    chunked_data_container_name: Optional[str] = None

    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    def __post_init__(self):
        self.extracted_data_container_name = f"{self.id}-extracted"
        self.chunked_data_container_name = f"{self.id}-chunked"

    def mark_running(self, step: JobStep):
        if self.current_step is not None:
            expected_index = STEP_ORDER.index(self.current_step) + 1
            if expected_index >= len(STEP_ORDER) or STEP_ORDER[expected_index] != step:
                raise ValueError(
                    f"Invalid step transition: cannot go from {self.current_step} to {step}"
                )
        elif step != STEP_ORDER[0]:
            raise ValueError(f"Job must start with {STEP_ORDER[0]} step, not {step}")

        self.status = JobStatus.RUNNING
        self.current_step = step
        self.updated_at = datetime.now(UTC)

    def mark_completed(self):
        self.status = JobStatus.COMPLETED
        self.updated_at = datetime.now(UTC)

    def mark_failed(self, error: str):
        self.status = JobStatus.FAILED
        self.error = error
        self.updated_at = datetime.now(UTC)

    def to_json(self) -> str:
            return json.dumps(asdict(self), default=str)

    @classmethod
    def from_json(cls, json_str: str) -> "Job":
        data = json.loads(json_str)
        return cls(**data)
