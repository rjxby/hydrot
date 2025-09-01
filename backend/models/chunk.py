from __future__ import annotations
from dataclasses import dataclass, asdict, field
from typing import Optional, Dict, Any, List
import time


@dataclass
class ChunkingParams:
    """Top-level chunking parameters stored once alongside chunk payloads."""
    chunk_tokens_length: int
    overlap_tokens_length: int

    @staticmethod
    def from_json(d: Dict[str, Any]) -> "ChunkingParams":
        return ChunkingParams(
            chunk_tokens_length=int(d.get("chunk_tokens_length", 0)),
            overlap_tokens_length=int(d.get("overlap_tokens_length", 0)),
        )

    def to_json(self) -> Dict[str, int]:
        return {"chunk_tokens_length": self.chunk_tokens_length, "overlap_tokens_length": self.overlap_tokens_length}


@dataclass
class Chunk:
    """Compact canonical chunk representation — JSON shape must match this dataclass."""
    id: str
    text: str
    token_count: Optional[int] = None
    section_header: Optional[str] = None
    section_index: Optional[int] = None
    paragraph_index: Optional[int] = None
    chunk_index: Optional[int] = None
    source_path: Optional[str] = None
    created_at: Optional[str] = None
    meta: Dict[str, Any] = field(default_factory=dict)

    _KNOWN = {
        "id",
        "text",
        "token_count",
        "section_header",
        "section_index",
        "paragraph_index",
        "chunk_index",
        "source_path",
        "created_at",
        "meta",
    }

    @staticmethod
    def from_json(d: Dict[str, Any]) -> "Chunk":
        if not isinstance(d, dict):
            raise TypeError("Chunk.from_json_dict expects a dict")
        filtered = {k: v for k, v in d.items() if k in Chunk._KNOWN}
        if "id" not in filtered or "text" not in filtered:
            raise ValueError("Chunk JSON must include 'id' and 'text'")
        # coerce ints where reasonable
        for int_field in ("token_count", "section_index", "paragraph_index", "chunk_index"):
            if int_field in filtered and filtered[int_field] is not None:
                filtered[int_field] = int(filtered[int_field])
        filtered.setdefault("meta", {})
        return Chunk(**filtered)

    def to_json(self) -> Dict[str, Any]:
        # compact serialisation: drop None fields
        return {k: v for k, v in asdict(self).items() if v is not None}

    def estimate_tokens(self) -> int:
        if self.token_count is not None:
            return int(self.token_count)
        return len(self.text.split())

    def to_index(self, embedding: List[float]) -> Dict[str, Any]:
        """Document shape used for indexing in OpenSearch."""
        doc = {
            "chunk_id": self.id,
            "text": self.text,
            "token_count": self.estimate_tokens(),
            "section_header": self.section_header,
            "section_index": self.section_index,
            "paragraph_index": self.paragraph_index,
            "chunk_index": self.chunk_index,
            "source_path": self.source_path,
            "embedding": embedding,
            "created_at": self.created_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if self.meta:
            doc["meta"] = self.meta
        return doc
