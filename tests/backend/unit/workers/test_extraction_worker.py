from io import BytesIO
import pytest
from unittest import mock

from backend.models.job import Job, JobStep
from backend.workers.extraction_worker import ExtractionWorker


@pytest.fixture
def extraction_worker(mock_job_service, mock_input_queue, mock_output_queue, mock_storage_provider):
    return ExtractionWorker(
        service=mock_job_service,
        input_queue=mock_input_queue,
        output_queue=mock_output_queue,
        storage_provider=mock_storage_provider,
    )


def test_extraction_worker_processes_file(extraction_worker, mock_storage_provider, mock_job_service):
    # Arrange
    job = Job(id="job123", source_container="fake-container", current_step=JobStep.EXTRACTION)

    mock_storage_provider.list_files.return_value = ["comprehend_test.md"]
    mock_storage_provider.download.return_value = BytesIO(b"Test content")

    # Act
    extraction_worker._handle_job(job)

    # Assert
    mock_storage_provider.list_files.assert_called_once_with("fake-container")
    mock_storage_provider.download.assert_called_once_with(
        "fake-container", "comprehend_test.md"
    )
    mock_storage_provider.create_container_if_not_exists.assert_called_once_with(job.extracted_data_container_name)
    mock_storage_provider.upload.assert_called_once_with(
        job.extracted_data_container_name, "comprehend_test.md.json", mock.ANY
    )
    mock_job_service.start_step.assert_called_once_with(job, JobStep.EXTRACTION)
    mock_job_service.complete_step.assert_called_once_with(job, JobStep.EXTRACTION)