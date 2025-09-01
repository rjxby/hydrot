import pytest
from unittest import mock

import backend.workers.inference_worker as iw_module
from backend.workers.inference_worker import InferenceWorker


@pytest.fixture
def mock_inference_service():
    return mock.MagicMock()


@pytest.fixture
def mock_tokenizer_provider():
    provider = mock.MagicMock()
    provider.count.return_value = 5
    return provider


@pytest.fixture
def mock_embedding_provider():
    provider = mock.MagicMock()
    provider.embed.return_value = [0.1, 0.2, 0.3]
    return provider


@pytest.fixture
def mock_index_provider():
    provider = mock.Mock()
    provider.search.return_value = ["context1", "context2"]
    return provider


@pytest.fixture
def mock_inference_provider():
    provider = mock.Mock()
    provider.generate.return_value = "final answer"
    return provider


@pytest.fixture
def inference_worker(
    mock_inference_service,
    mock_input_queue,
    mock_tokenizer_provider,
    mock_embedding_provider,
    mock_index_provider,
    mock_inference_provider,
):
    return InferenceWorker(
        service=mock_inference_service,
        input_queue=mock_input_queue,
        tokenizer_provider=mock_tokenizer_provider,
        embedding_provider=mock_embedding_provider,
        index_provider=mock_index_provider,
        inference_provider=mock_inference_provider,
    )


def make_inference_payload(model="gemma3:270m", query="What is AI?"):
    return iw_module.Inference(query=query, model=model).to_json()


def test_inference_worker_happy_path(inference_worker, mock_inference_service, mock_embedding_provider, mock_index_provider, mock_inference_provider):
    # Arrange
    payload = make_inference_payload()

    # Act
    inference_worker._handle(payload)

    # Assert
    mock_embedding_provider.embed.assert_called_once_with("What is AI?")
    mock_index_provider.search.assert_called_once()
    mock_inference_provider.generate.assert_called_once_with(
        "What is AI?",
        "gemma3:270m",
        ["context1", "context2"],
    )
    mock_inference_service.succeed_inference.assert_called_once()
    inference = mock_inference_service.succeed_inference.call_args[0][0]
    assert inference.answer == "final answer"


def test_inference_worker_handles_failure(inference_worker, mock_inference_service, mock_embedding_provider):
    # Arrange
    payload = make_inference_payload()
    mock_embedding_provider.embed.side_effect = RuntimeError("embedding failed")

    # Act
    inference_worker._handle(payload)

    # Assert
    mock_inference_service.fail_inference.assert_called_once()
    args, _ = mock_inference_service.fail_inference.call_args
    assert payload in args  # inference_payload passed
    assert "embedding failed" in args[1]


def test_calculate_context_size_valid_model(inference_worker, mock_tokenizer_provider):
    # Arrange
    query = "abc"
    mock_tokenizer_provider.count.return_value = 10

    # Act
    result = inference_worker._calculate_context_size("gemma3:270m", query)

    # Assert
    # (32000 - 10) * 0.3
    assert result == int((32000 - 10) * 0.3)


def test_calculate_context_size_unsupported_model_raises(inference_worker):
    with pytest.raises(ValueError, match="Unsupported model: unknown-model"):
        inference_worker._calculate_context_size("unknown-model", "query")
