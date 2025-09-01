from typing import Iterable, List
from ollama import Client
from backend.providers.embedding.base_embedding_provider import BaseEmbeddingProvider


class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    """
    Ollama embedding provider.
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        model_dimension: int,
        timeout_seconds: int = 60,
        normalize: bool = True,
    ):
        super().__init__(self.__class__.__name__)

        if not base_url:
            raise ValueError("base_url is required")
        if not model:
            raise ValueError("model is required")
        if model_dimension <= 0:
            raise ValueError("model_dimension must be > 0")

        self.client = Client(host=base_url.rstrip("/"))
        self.model = model
        self.model_dimension = model_dimension
        self.timeout_seconds = timeout_seconds
        self.normalize = normalize
        self.logger.info(
            "OllamaEmbeddingProvider ready host=%s model=%s dim=%s",
            base_url,
            model,
            model_dimension,
        )

    def _extract_embedding(self, resp) -> List[float]:
        """
        Extract embedding vector from Ollama response object.
        """
        if resp is None:
            raise RuntimeError("Empty response from Ollama")

        if hasattr(resp, "embeddings") and resp.embeddings:
            return [float(x) for x in resp.embeddings[0]]

        if isinstance(resp, dict):
            for key in ("embedding", "embeddings"):
                if key in resp and resp[key]:
                    val = resp[key]
                    if isinstance(val[0], (list, tuple)):
                        return [float(x) for x in val[0]]
                    return [float(x) for x in val]

            if "data" in resp and resp["data"]:
                emb = resp["data"][0].get("embedding")
                if emb:
                    return [float(x) for x in emb]

        if isinstance(resp, (list, tuple)) and resp:
            if isinstance(resp[0], (list, tuple)):
                return [float(x) for x in resp[0]]
            return [float(x) for x in resp]

        raise RuntimeError(f"Unable to parse embedding from Ollama response: {resp!r}")

    def _validate_and_normalize(self, vec: List[float], idx: int) -> List[float]:
        if not vec:
            raise RuntimeError(f"Empty or invalid embedding for index {idx}")
        vec = [float(x) for x in vec]
        if self.normalize:
            vec = self._l2_norm(vec)
        if len(vec) != self.model_dimension:
            raise RuntimeError(
                f"Embedding dim mismatch at index {idx}: expected {self.model_dimension}, got {len(vec)}"
            )
        return vec

    def embed_many(self, texts: Iterable[str]) -> List[List[float]]:
        texts_list = list(texts)
        if not texts_list:
            return []

        results: List[List[float]] = []
        for idx, txt in enumerate(texts_list):
            try:
                self.logger.debug("Ollama embedding idx=%d len=%d", idx, len(txt or ""))
                resp = self.client.embed(
                    model=self.model, input=txt, keep_alive=self.timeout_seconds
                )
                self.logger.debug("Ollama raw resp idx=%d: %s", idx, resp)

                emb = self._extract_embedding(resp)
                emb = self._validate_and_normalize(emb, idx)
                results.append(emb)
            except Exception as e:
                self.logger.exception("Failed embedding index %s: %s", idx, e)
                raise

        return results

    def embed(self, text: str) -> List[float]:
        return self.embed_many([text])[0]
