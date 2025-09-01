from io import BytesIO
import json
import uuid
from typing import List, Dict, Any

from backend.models.content_types.content_type import ContentType
from backend.models.job import Job, JobStep
from backend.models.chunk import Chunk, ChunkingParams
from backend.providers.queue.base_queue_provider import BaseQueueProvider
from backend.providers.storage.base_storage_provider import BaseStorageProvider
from backend.providers.tokenizer.base_tokenizer_provider import BaseTokenizerProvider
from backend.services.job_service import JobService
from backend.workers.base_job_worker import BaseJobWorker


class ChunkingWorker(BaseJobWorker):
    def __init__(
        self,
        service: JobService,
        input_queue: BaseQueueProvider,
        output_queue: BaseQueueProvider,
        storage_provider: BaseStorageProvider,
        tokenizer_provider: BaseTokenizerProvider,
        *,
        chunk_tokens_length: int = 512,
        overlap_tokens_length: int = 64
    ):
        super().__init__(self.__class__.__name__, service, input_queue, output_queue)
        self.storage_provider = storage_provider
        self.tokenizer_provider = tokenizer_provider
        self.chunk_tokens_length = int(chunk_tokens_length)
        self.overlap_tokens_length = int(overlap_tokens_length)

    def _handle_job(self, job: Job):
        self.service.start_step(job, JobStep.CHUNKING)
        self.logger.info("Chunking job %s", job.id)
        try:
            self._run_chunking(job)
            self.service.complete_step(job, JobStep.CHUNKING)
            self.output_queue.send_message(job.to_json())
        except Exception:
            self.logger.exception("Chunking failed for job %s", job.id)
            self.service.fail_job(job, "Chunking failed")

    def _run_chunking(self, job: Job) -> None:
        if not job.extracted_data_container_name:
            self.logger.warning("No extracted data container for job %s", job.id)
            return

        blobs = self.storage_provider.list_files(job.extracted_data_container_name) or []
        if not blobs:
            self.logger.warning("No extracted data blobs for job %s", job.id)
            return

        self.storage_provider.create_container_if_not_exists(job.chunked_data_container_name)

        for blob_name in blobs:
            try:
                self._process_blob(job, job.extracted_data_container_name, blob_name)
            except Exception:
                self.logger.exception("Failed processing blob %s", blob_name)

    def _process_blob(self, job: Job, container: str, blob_name: str) -> None:
        bio = self.storage_provider.download(container, blob_name)
        raw = bio.read().decode("utf-8")
        payload = json.loads(raw)

        chunks: List[Chunk] = []
        counter = 0

        for section_index, section in enumerate(payload.get("sections", [])):
            header = section.get("header", "")
            for paragraph_index, paragraph in enumerate(section.get("paragraphs", [])):
                units = self._paragraph_to_sentence_units(paragraph)
                if not units:
                    continue

                current_sentences: List[str] = []
                current_tokens = 0

                for sentence in units:
                    s = sentence.strip()
                    if not s:
                        continue
                    s_tokens = self.tokenizer_provider.count(s)

                    # If a single sentence >= base size, emit it alone
                    if s_tokens >= self.chunk_tokens_length:
                        if current_sentences:
                            chunks.append(self._make_chunk("\n".join(current_sentences), counter, header, section_index, paragraph_index))
                            counter += 1
                            current_sentences = []
                            current_tokens = 0

                        chunks.append(self._make_chunk(s, counter, header, section_index, paragraph_index))
                        counter += 1
                        continue

                    # normal accumulation
                    if current_tokens + s_tokens <= self.chunk_tokens_length:
                        current_sentences.append(s)
                        current_tokens += s_tokens
                        continue

                    # flush current chunk
                    if current_sentences:
                        chunks.append(self._make_chunk("\n".join(current_sentences), counter, header, section_index, paragraph_index))
                        counter += 1

                    # build overlap tail from previous chunk (token based)
                    tail: List[str] = []
                    if self.overlap_tokens_length > 0 and chunks:
                        prev_text = chunks[-1].text
                        prev_sentences = [p for p in prev_text.split("\n") if p.strip()]
                        tail_tokens = 0
                        for ps in reversed(prev_sentences):
                            ps_toks = self.tokenizer_provider.count(ps)
                            if tail_tokens + ps_toks <= self.overlap_tokens_length:
                                tail.insert(0, ps)
                                tail_tokens += ps_toks
                            else:
                                break

                    current_sentences = tail + [s] if tail else [s]
                    current_tokens = sum(self.tokenizer_provider.count(x) for x in current_sentences)

                # flush any leftover
                if current_sentences:
                    chunks.append(self._make_chunk("\n".join(current_sentences), counter, header, section_index, paragraph_index))
                    counter += 1

        out_name = f"{blob_name}.chunks.json"
        top_level_params = ChunkingParams(self.chunk_tokens_length, self.overlap_tokens_length)
        out_payload = {"chunks": [c.to_json() for c in chunks], "chunking_params": top_level_params.to_json()}

        bio_out = BytesIO(json.dumps(out_payload, indent=2).encode("utf-8"))
        # important: ensure the BytesIO is at start so callers/tests can read it
        bio_out.seek(0)

        try:
            self.storage_provider.upload(job.chunked_data_container_name, out_name, bio_out)
            self.logger.info("Wrote %d chunks to %s", len(chunks), out_name)
        except Exception:
            self.logger.exception("Failed to save chunks to %s", out_name)

    def _paragraph_to_sentence_units(self, paragraph: Dict[str, Any]) -> List[str]:
        raw_type = paragraph.get("type", "text")
        # normalize incoming type: accept both enum or value
        try:
            ptype = ContentType(raw_type) if not isinstance(raw_type, ContentType) else raw_type
        except Exception:
            # if conversion fails default to text
            ptype = ContentType.TEXT

        if ptype == ContentType.TEXT:
            sentences = paragraph.get("sentences")
            if sentences:
                return [s for s in sentences if s and s.strip()]
            return [s.strip() for s in (paragraph.get("text", "") or "").splitlines() if s.strip()]

        if ptype == ContentType.LIST:
            return [str(i).strip() for i in (paragraph.get("items") or []) if str(i).strip()]

        if ptype == ContentType.CODE:
            code_text = paragraph.get("text", "")
            return [code_text] if code_text else []

        if ptype == ContentType.TABLE:
            rows = paragraph.get("rows", []) or []
            return [" | ".join(map(str, r)) for r in rows if r]

        # fallback
        text = paragraph.get("text", "") or ""
        return [text.strip()] if text.strip() else []

    def _make_chunk(self, text: str, index: int, header: str, section_index: int, paragraph_index: int) -> Chunk:
        return Chunk(
            id=str(uuid.uuid4()),
            text=text,
            token_count=int(self.tokenizer_provider.count(text)),
            section_header=header,
            section_index=int(section_index),
            paragraph_index=int(paragraph_index),
            chunk_index=int(index),
            source_path=None,
            created_at=None,
            meta={}
        )
