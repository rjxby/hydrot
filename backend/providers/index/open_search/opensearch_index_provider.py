from typing import Any, Dict, List, Optional

from opensearchpy import OpenSearch
from backend.providers.index.base_index_provider import BaseIndexProvider
from backend.providers.index.open_search.models import BulkAction

SOURCE_INCLUDES = (
        "chunk_id", "text", "token_count",
        "section_header", "section_index",
        "paragraph_index", "chunk_index",
        "source_path", "created_at", "meta",
    )

class OpenSearchIndexProvider(BaseIndexProvider):
    def __init__(
        self,
        host: str,
        port: int,
        index_name: str,
        index_dimension: int,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ):
        super().__init__(self.__class__.__name__)

        if not host:
            raise ValueError(f"{self.__class__.__name__} requires host")
        if not port:
            raise ValueError(f"{self.__class__.__name__} requires port")
        if not index_name:
            raise ValueError(f"{self.__class__.__name__} requires index_name")
        if not index_dimension:
            raise ValueError(f"{self.__class__.__name__} requires index_dimension")

        self.index_name = index_name
        self.index_dimension = index_dimension

        http_auth = None
        if username and password:
            http_auth = (username, password)

        self.client = OpenSearch(
            hosts=[{"host": host, "port": port}], http_auth=http_auth, timeout=30
        )
        self._ensure_index()

    def _ensure_index(self) -> None:
        try:
            if self.client.indices.exists(index=self.index_name):
                return

            mapping = {
                "settings": {"index": {"number_of_shards": 1, "number_of_replicas": 0, "knn": True}},
                "mappings": {
                    "properties": {
                        "chunk_id": {"type": "keyword"},
                        "text": {"type": "text"},
                        "token_count": {"type": "integer"},
                        "section_header": {"type": "keyword"},
                        "section_index": {"type": "integer"},
                        "paragraph_index": {"type": "integer"},
                        "chunk_index": {"type": "integer"},
                        "source_path": {"type": "keyword"},
                        "embedding": {"type": "knn_vector", "dimension": self.index_dimension},
                        "created_at": {"type": "date"},
                        "meta": {"type": "object", "enabled": False},
                    }
                },
            }

            self.client.indices.create(index=self.index_name, body=mapping)
            self.logger.info("Created index %s (dims=%s)", self.index_name, self.index_dimension)
        except Exception as e:
            self.logger.exception("Index creation failed: %s", e)
            raise

    def _build_bulk_body(self, actions: List[Dict[str, Any]]) -> str:
        """
        Build bulk NDJSON body by normalizing each raw action into a BulkAction,
        letting that dataclass validate and serialize it.
        """
        if not actions:
            return ""

        lines: List[str] = []
        for raw in actions:
            # convert / validate
            action = BulkAction.from_raw(raw, default_index=self.index_name)
            # extend lines with the action's bulk-serialized lines
            lines.extend(action.to_bulk_lines(default_index=self.index_name))

        # trailing newline required by bulk API
        return "\n".join(lines) + "\n"

    def bulk_insert(self, documents: List[Dict[str, Any]]) -> None:
        if not documents:
            return

        try:
            body = self._build_bulk_body(documents)
            resp = self.client.bulk(body=body, refresh=False)
            if resp is None:
                raise RuntimeError("Empty response from OpenSearch bulk API")

            if isinstance(resp, dict) and resp.get("errors"):
                items_with_errors = []
                for item in resp.get("items", [])[:5]:
                    items_with_errors.append(item)
                self.logger.error("Bulk insert reported errors: %s", items_with_errors)
                raise RuntimeError("OpenSearch reported errors during bulk insert")

            self.logger.debug("Bulk insert completed: inserted=%s", len(documents))
        except Exception:
            self.logger.exception("Bulk insert failed")
            raise

    @staticmethod
    def _candidate_pool(top_k: int) -> int:
        return min(max(top_k * 5, 50), 500)

    def search(
        self,
        query_embedding: List[float],
        token_size_limit: int,
        top_k: int = 10,
    ) -> List[Dict]:
        """
        Vector search limited by token_count budget.
        """
        if not query_embedding:
            return []
        if len(query_embedding) != self.index_dimension:
            raise ValueError(
                f"query_embedding length {len(query_embedding)} != index_dimension {self.index_dimension}"
            )

        pool = self._candidate_pool(top_k)

        body_knn = {
            "size": pool,
            "track_total_hits": False,
            "_source": {
                "excludes": ["embedding"],
            },
            "query": {
                "knn": {
                    "embedding": {
                        "vector": query_embedding,
                        "k": pool,
                    }
                }
            },
        }

        resp = self.client.search(index=self.index_name, body=body_knn)

        if not resp:
            raise RuntimeError("Empty response from OpenSearch search API")

        hits = resp.get("hits", {}).get("hits", [])
        if not hits:
            return []

        selected: List[Dict] = []
        cumulative_tokens = 0

        for h in hits:
            src = h.get("_source") or {}
            try:
                hit_token_count = int(src.get("token_count", 0) or 0)
            except Exception:
                hit_token_count = 0

            # preserve your greedy budget logic
            if selected and (cumulative_tokens + hit_token_count) > token_size_limit:
                break

            selected.append({"score": h.get("_score"), "source": src})
            cumulative_tokens += hit_token_count

            if len(selected) >= top_k:
                break

        if not selected and hits:
            # ensure at least one hit if every candidate exceeds the budget
            h0 = hits[0]
            selected.append({"score": h0.get("_score"), "source": h0.get("_source", {})})

        return selected
