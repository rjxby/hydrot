from unittest import mock

import pytest


@pytest.fixture
def mock_storage_provider():
    return mock.MagicMock()


@pytest.fixture
def mock_job_service():
    return mock.MagicMock()


@pytest.fixture
def mock_input_queue():
    return mock.MagicMock()


@pytest.fixture
def mock_output_queue():
    return mock.MagicMock()