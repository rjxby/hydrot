import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class BulkAction:
    """
    Unified representation of one bulk action. Accepts the forms you previously
    supported (plain doc, dict with _source, dict with _op_type, etc).
    Use from_raw(...) to create one from the raw dict passed by callers.
    """
    op_type: str = "index"  # default for plain docs
    index: Optional[str] = None
    id: Optional[str] = None
    source: Optional[Dict[str, Any]] = None  # corresponds to "_source"
    doc: Optional[Dict[str, Any]] = None     # corresponds to "doc"
    body: Optional[Dict[str, Any]] = None    # corresponds to "body"
    # any extra fields (useful if original doc had additional keys)
    extras: Dict[str, Any] = field(default_factory=dict)

    ALLOWED_OPS = {"index", "create", "delete", "update"}

    @classmethod
    def from_raw(cls, raw: Dict[str, Any], default_index: str) -> "BulkAction":
        """
        Parse a raw action/document into a BulkAction. This handles:
          - a raw doc (no _op_type/_source/_index): becomes op_type=index with extras=raw
          - raw with "_source": BulkAction.source set (index defaulted to _index if present)
          - raw with "_op_type": interprets fields accordingly
        """
        # if _source style action
        if "_source" in raw:
            return cls(
                op_type="index",
                index=raw.get("_index", default_index),
                id=raw.get("_id"),
                source=raw["_source"],
            )

        # explicit op type actions
        op = raw.get("_op_type")
        if op:
            op = str(op)
            if op not in cls.ALLOWED_OPS:
                raise ValueError(f"Unsupported _op_type: {op}")

            # meta
            idx = raw.get("_index", default_index)
            _id = raw.get("_id")

            # prefer structured payloads first
            doc = raw.get("doc")
            body = raw.get("body")

            # If index/create with no doc/body, fall back to the remaining keys (exclude meta)
            extras = {}
            if op in ("index", "create") and doc is None and body is None:
                extras = {k: v for k, v in raw.items() if k not in ("_op_type", "_index", "_id")}

            # For update, server expects {"doc": ...} — normalize payload into doc
            if op == "update" and doc is None and body is not None:
                doc = body

            return cls(op_type=op, index=idx, id=_id, doc=doc, body=body, extras=extras)

        # plain doc => index into default index; keep entire dict as extras/payload
        return cls(op_type="index", index=default_index, extras={k: v for k, v in raw.items()})

    def validate(self) -> None:
        if self.op_type not in self.ALLOWED_OPS:
            raise ValueError(f"Invalid op_type: {self.op_type}")

        if self.op_type == "delete" and not self.id:
            raise ValueError("delete op_type requires an _id")

    def to_bulk_lines(self, default_index: str) -> List[str]:
        """
        Return the lines (already JSON encoded str) to append to the bulk body.
        Each action may produce 1 or 2 lines depending on op.
        """
        self.validate()
        idx = self.index or default_index

        # Case: explicit source (was _source)
        if self.source is not None:
            meta = {"index": {"_index": idx}}
            if self.id:
                meta["index"]["_id"] = self.id
            return [json.dumps(meta), json.dumps(self.source)]

        # delete
        if self.op_type == "delete":
            meta = {"delete": {"_index": idx, "_id": self.id}}
            return [json.dumps(meta)]

        # index/create
        if self.op_type in ("index", "create"):
            meta = {self.op_type: {"_index": idx}}
            if self.id:
                meta[self.op_type]["_id"] = self.id

            # payload priority: doc, body, extras (remaining fields), or empty {}
            payload = self.doc if self.doc is not None else self.body if self.body is not None else self.extras
            # ensure payload is a dict (can't be None for index/create; empty dict is OK)
            payload = payload or {}
            return [json.dumps(meta), json.dumps(payload)]

        # update
        if self.op_type == "update":
            meta = {"update": {"_index": idx}}
            if self.id:
                meta["update"]["_id"] = self.id
            payload = self.doc or self.body or {}
            # OpenSearch/Elasticsearch expects {"doc": {...}} for partial updates
            return [json.dumps(meta), json.dumps({"doc": payload})]

        # fallback (shouldn't be reached due to validate())
        raise RuntimeError(f"Unhandled op_type: {self.op_type}")