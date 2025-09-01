import time
import pytest
import requests
from backend.config.di import get_job_service
from backend.models.job import JobStatus

@pytest.mark.integration
def test_job_pipeline(test_blob_container, upload_file):
    # --- Arrange ---
    container_name = test_blob_container()
    upload_file(container_name, "tests/data/comprehend_test.md", "comprehend_test.md")

    service = get_job_service()

    # --- Act ---
    resp = requests.post(
        "http://localhost:8000/jobs/",
        params={"source_container": container_name}
    )
    assert resp.status_code == 200
    job_id = resp.json()

    # Wait for the job to reach EMBEDDING step
    deadline = time.time() + 10  # 10s timeout
    final_job = None
    while time.time() < deadline:
        job = service.get_job(job_id)
        if job and job.status == JobStatus.COMPLETED:
            final_job = job
            break
        time.sleep(0.5)

    # --- Assert ---
    if not final_job:
        pytest.fail("Job did not reach COMPLETED state in time")
