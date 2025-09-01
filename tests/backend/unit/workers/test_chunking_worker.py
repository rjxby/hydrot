from io import BytesIO
import json
import pytest
from unittest import mock

from backend.models.job import Job, JobStep
from backend.models.content_types.content_type import ContentType
from backend.workers.chunking_worker import ChunkingWorker


@pytest.fixture
def mock_tokenizer_provider():
    mock_tokenizer = mock.Mock()
    mock_tokenizer.count.side_effect = lambda text: len(text.split())
    return mock_tokenizer


@pytest.fixture
def chunking_worker(mock_job_service, mock_input_queue, mock_output_queue, mock_storage_provider, mock_tokenizer_provider):
    return ChunkingWorker(
        service=mock_job_service,
        input_queue=mock_input_queue,
        output_queue=mock_output_queue,
        storage_provider=mock_storage_provider,
        tokenizer_provider=mock_tokenizer_provider,
        chunk_tokens_length=5,
        overlap_tokens_length=2
    )


def make_job_with_data(container_name="fake-container", blob_name="test.json", data=None):
    job = Job(id="job123", source_container="test-container", extracted_data_container_name=container_name, current_step=JobStep.CHUNKING)
    if data is None:
        data = {
            "sections": [
                {"header": "Section 1", "paragraphs": [{"type": ContentType.TEXT.value, "text": "Hello world.\nThis is a test.\nChunk me!"}]}
            ]
        }
    mock_storage = mock.Mock()
    mock_storage.list_files.return_value = [blob_name]
    mock_storage.download.return_value = BytesIO(json.dumps(data).encode("utf-8"))
    return job, mock_storage, blob_name


def test_chunking_worker_runs_and_uploads(chunking_worker, mock_job_service, mock_output_queue):
    job, mock_storage, blob_name = make_job_with_data()
    chunking_worker.storage_provider = mock_storage

    # Act
    chunking_worker._handle_job(job)

    # Assert job service calls
    mock_job_service.start_step.assert_called_once_with(job, JobStep.CHUNKING)
    mock_job_service.complete_step.assert_called_once_with(job, JobStep.CHUNKING)

    # Assert storage calls
    mock_storage.list_files.assert_called_once_with(job.extracted_data_container_name)
    mock_storage.download.assert_called_once_with(job.extracted_data_container_name, blob_name)
    assert mock_storage.upload.call_count == 1

    # Assert output queue sends job JSON
    mock_output_queue.send_message.assert_called_once()
    uploaded_payload = json.loads(mock_storage.upload.call_args[0][2].read())
    assert "chunks" in uploaded_payload
    assert len(uploaded_payload["chunks"]) > 0


def test_paragraph_to_sentence_units(chunking_worker):
    # Text paragraph
    para = {"type": ContentType.TEXT.value, "text": "Line one.\nLine two."}
    units = chunking_worker._paragraph_to_sentence_units(para)
    assert units == ["Line one.", "Line two."]

    # List paragraph
    para = {"type": ContentType.LIST.value, "items": ["item1", "item2"]}
    units = chunking_worker._paragraph_to_sentence_units(para)
    assert units == ["item1", "item2"]

    # Code paragraph
    para = {"type": ContentType.CODE.value, "text": "print('hi')"}
    units = chunking_worker._paragraph_to_sentence_units(para)
    assert units == ["print('hi')"]

    # Table paragraph
    para = {"type": ContentType.TABLE.value, "rows": [[1, 2], [3, 4]]}
    units = chunking_worker._paragraph_to_sentence_units(para)
    assert units == ["1 | 2", "3 | 4"]
