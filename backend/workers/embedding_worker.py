import json
from typing import Any, Iterable, List

from backend.models.job import Job, JobStep
from backend.models.chunk import Chunk
from backend.providers.embedding.ollama_embedding_provider import OllamaEmbeddingProvider
from backend.providers.index.base_index_provider import BaseIndexProvider
from backend.providers.queue.base_queue_provider import BaseQueueProvider
from backend.providers.storage.base_storage_provider import BaseStorageProvider
from backend.services.job_service import JobService
from backend.workers.base_job_worker import BaseJobWorker


class EmbeddingWorker(BaseJobWorker):
    """
    EmbeddingWorker:
    - Batches texts for the embedding provider (embedding_batch_size).
    - Indexes once per blob.
    """

    def __init__(
        self,
        service: JobService,
        input_queue: BaseQueueProvider,
        storage_provider: BaseStorageProvider,
        embedding_provider: OllamaEmbeddingProvider,
        index_provider: BaseIndexProvider,
        *,
        embedding_batch_size: int = 64,
    ):
        super().__init__(self.__class__.__name__, service, input_queue)
        self.storage_provider = storage_provider
        self.embedding_provider = embedding_provider
        self.index_provider = index_provider
        self.embedding_batch_size = max(1, int(embedding_batch_size))

    def _handle_job(self, job: Job) -> None:
        self.service.start_step(job, JobStep.EMBEDDING)
        self.logger.info("Embedding job %s", job.id)
        try:
            self._run_embedding(job)
            self.service.complete_step(job, JobStep.EMBEDDING)
        except Exception as e:
            self.logger.exception("Embedding step failed for job %s", job.id)
            self.service.fail_job(job, str(e))

    def _run_embedding(self, job: Job) -> None:
        if job.chunked_data_container_name is None:
            self.logger.warning("No chunked data container for job %s", job.id)
            return

        blobs = self.storage_provider.list_files(job.chunked_data_container_name) or []
        if not blobs:
            self.logger.warning("No chunked data blobs for job %s", job.id)
            return

        for blob_name in blobs:
            try:
                self._process_blob(job, job.chunked_data_container_name, blob_name)
            except Exception:
                self.logger.exception("Failed processing blob %s", blob_name)

    def _process_blob(self, job: Job, container: str, blob_name: str) -> None:
        """Download a blob that contains {"chunks": [...]} and embed+index the chunks."""
        bio = self.storage_provider.download(container, blob_name)
        raw = bio.read().decode("utf-8")
        payload = json.loads(raw)

        chunks = self._ensure_chunks_typed(payload.get("chunks", []))
        if not chunks:
            self.logger.info("No chunks found in %s", blob_name)
            return

        pending_index_docs: List[dict] = []

        # Process chunks in batches for embedding
        i = 0
        total = len(chunks)
        while i < total:
            batch_chunks = chunks[i : i + self.embedding_batch_size]
            texts = [c.text for c in batch_chunks]

            embeddings = self.embedding_provider.embed_many(texts)
            if not isinstance(embeddings, list) or len(embeddings) != len(batch_chunks):
                raise RuntimeError(
                    "Embedding provider returned unexpected result: expected list of same length as texts"
                )

            for ch, emb in zip(batch_chunks, embeddings):
                doc = ch.to_index(embedding=emb)
                pending_index_docs.append(doc)

            i += self.embedding_batch_size

        # index all docs for this blob in one call
        self.index_provider.bulk_insert(pending_index_docs)

        self.logger.info("Indexed %d chunks for job %s (blob %s)", len(chunks), job.id, blob_name)

    def _ensure_chunks_typed(self, chunks_raw: Iterable[Any]) -> List[Chunk]:
        typed: List[Chunk] = []
        for c in chunks_raw:
            if isinstance(c, Chunk):
                typed.append(c)
            elif isinstance(c, dict):
                typed.append(Chunk.from_json(c))
            else:
                try:
                    typed.append(Chunk.from_json(dict(c)))
                except Exception as e:
                    self.logger.exception("Failed to coerce chunk to Chunk object: %s", e)
                    raise
        return typed
