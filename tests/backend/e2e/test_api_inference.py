import time
import pytest
import requests
from backend.config.di import get_inference_service
from backend.models.inference import InferenceStatus

# IMPORTANT: Could fail if environment is not quick enough to generate model inference
@pytest.mark.integration
def test_inference_pipeline():
    # --- Arrange ---
    service = get_inference_service()
    query = "Which is the value of the Target blob prefix?"
    model = "gemma3:270m"

    # --- Act ---
    resp = requests.post(
        "http://localhost:8000/inferences/",
        params={"query": query, "model": model}
    )
    assert resp.status_code == 200
    inference_id = resp.json()

    # Wait for the inference to complete
    deadline = time.time() + 15  # 15s timeout
    final_inf = None
    while time.time() < deadline:
        inf = service.get_inference(inference_id)
        if inf and inf.status == InferenceStatus.COMPLETED:
            final_inf = inf
            break
        time.sleep(0.5)

    # --- Assert ---
    if not final_inf:
        pytest.fail("Inference did not reach COMPLETED state in time")

    assert final_inf.answer is not None
    assert final_inf.status == InferenceStatus.COMPLETED


@pytest.mark.integration
def test_inference_cancel():
    # --- Arrange ---
    query = "Cancel test query"
    model = "gemma3:270m"
    resp = requests.post(
        "http://localhost:8000/inferences/",
        params={"query": query, "model": model}
    )
    assert resp.status_code == 200
    inference_id = resp.json()

    # --- Act ---
    resp_cancel = requests.post(f"http://localhost:8000/inferences/{inference_id}/cancel")

    # --- Assert ---
    assert resp_cancel.status_code == 200
    data = resp_cancel.json()
    assert data["status"] in [InferenceStatus.COMPLETED, InferenceStatus.FAILED] or data["status"] == "cancelled"
