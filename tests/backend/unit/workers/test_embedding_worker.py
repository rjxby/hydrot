import json
from io import BytesIO
from unittest import mock

import pytest

from backend.models.job import Job, JobStep
from backend.workers.embedding_worker import EmbeddingWorker
import backend.workers.embedding_worker as ew_module


@pytest.fixture
def mock_embedding_provider():
    return mock.Mock()


@pytest.fixture
def mock_index_provider():
    return mock.Mock()


@pytest.fixture
def embedding_worker(mock_job_service, mock_input_queue, mock_storage_provider, mock_embedding_provider, mock_index_provider):
    return EmbeddingWorker(
        service=mock_job_service,
        input_queue=mock_input_queue,
        storage_provider=mock_storage_provider,
        embedding_provider=mock_embedding_provider,
        index_provider=mock_index_provider,
        embedding_batch_size=2,
    )


def make_job_with_chunks(container_name="fake-container", blob_name="chunks.json", chunks=None):
    job = Job(id="job123", source_container="test-container", chunked_data_container_name=container_name, current_step=JobStep.EMBEDDING)
    if chunks is None:
        chunks = [{"text": "dummy"}]
    mock_storage = mock.Mock()
    mock_storage.list_files.return_value = [blob_name]
    mock_storage.download.return_value = BytesIO(json.dumps({"chunks": chunks}).encode("utf-8"))
    return job, mock_storage, blob_name


def test_embedding_worker_runs_and_indexes(embedding_worker, mock_job_service, mock_index_provider):
    # Arrange
    job, mock_storage, blob_name = make_job_with_chunks()
    embedding_worker.storage_provider = mock_storage

    mock_chunk1 = mock.Mock()
    mock_chunk1.text = "text1"
    mock_chunk1.to_index.return_value = {"id": "c1"}

    mock_chunk2 = mock.Mock()
    mock_chunk2.text = "text2"
    mock_chunk2.to_index.return_value = {"id": "c2"}

    embedding_worker._ensure_chunks_typed = mock.Mock(return_value=[mock_chunk1, mock_chunk2])
    embedding_worker.embedding_provider.embed_many.return_value = [[0.1], [0.2]]

    # Act
    embedding_worker._handle_job(job)

    # Assert
    mock_job_service.start_step.assert_called_once_with(job, JobStep.EMBEDDING)
    mock_job_service.complete_step.assert_called_once_with(job, JobStep.EMBEDDING)

    mock_storage.list_files.assert_called_once_with(job.chunked_data_container_name)
    mock_storage.download.assert_called_once_with(job.chunked_data_container_name, blob_name)

    embedding_worker.embedding_provider.embed_many.assert_called_once_with(["text1", "text2"])
    mock_index_provider.bulk_insert.assert_called_once()
    inserted_docs = mock_index_provider.bulk_insert.call_args[0][0]
    assert isinstance(inserted_docs, list)
    assert len(inserted_docs) == 2
    assert inserted_docs[0] == {"id": "c1"}
    assert inserted_docs[1] == {"id": "c2"}


def test_embedding_worker_handles_invalid_embedding_length(embedding_worker):
    # Arrange
    job, mock_storage, blob_name = make_job_with_chunks()
    embedding_worker.storage_provider = mock_storage

    mock_chunk1 = mock.Mock()
    mock_chunk1.text = "text1"
    mock_chunk1.to_index.return_value = {"id": "c1"}

    mock_chunk2 = mock.Mock()
    mock_chunk2.text = "text2"
    mock_chunk2.to_index.return_value = {"id": "c2"}

    embedding_worker._ensure_chunks_typed = mock.Mock(return_value=[mock_chunk1, mock_chunk2])
    # embedding provider returns wrong number of embeddings (1 instead of 2)
    embedding_worker.embedding_provider.embed_many.return_value = [[0.1]]

    # Act
    embedding_worker._handle_job(job)

    # Assert
    # start/complete still called because _run_embedding swallows per-blob exceptions
    embedding_worker.service.start_step.assert_called_once_with(job, JobStep.EMBEDDING)
    embedding_worker.service.complete_step.assert_called_once_with(job, JobStep.EMBEDDING)
    # ensure no indexing occurred due to the embedding provider mismatch
    embedding_worker.index_provider.bulk_insert.assert_not_called()


def test_ensure_chunks_typed_coerces_dicts(embedding_worker, monkeypatch):
    # Arrange
    mock_chunk_obj = mock.Mock()
    # patch the Chunk.from_json used inside the module to return our mock object
    monkeypatch.setattr(ew_module.Chunk, "from_json", lambda d: mock_chunk_obj)

    # Act
    typed = embedding_worker._ensure_chunks_typed([{"text": "abc"}])

    # Assert
    assert isinstance(typed, list)
    assert typed == [mock_chunk_obj]
