import os
from uuid import uuid4
import pytest
from azure.storage.blob import BlobServiceClient

@pytest.fixture(scope="session")
def blob_client():
    """Shared Azure Blob client against Azurite (local emulator)."""
    return BlobServiceClient.from_connection_string(
        "DefaultEndpointsProtocol=http;"
        "AccountName=devstoreaccount1;"
        "AccountKey=Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/"
        "K1SZFPTOtr/KBHBeksoGMGw==;"
        "BlobEndpoint=http://localhost:10000/devstoreaccount1;"
    )

@pytest.fixture
def test_blob_container(blob_client):
    """
    Factory fixture to create/get a blob container with a custom name.
    Usage: container_name = test_blob_container("my-container")
    """
    def _create(container_name: str = str(uuid4())):
        container_client = blob_client.get_container_client(container_name)
        try:
            container_client.create_container()
        except Exception:
            pass  # container likely exists
        return container_name
    return _create

@pytest.fixture
def upload_file(blob_client):
    """
    Upload a file to a blob container.
    Usage: upload_file(container_name, file_path, blob_name=None) -> blob_name
    """
    def _upload(container_name: str, file_path: str, blob_name: str = None) -> str:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"{file_path} not found.")
        blob_name = blob_name or os.path.basename(file_path)
        blob_client.get_blob_client(container=container_name, blob=blob_name).upload_blob(
            open(file_path, "rb"), overwrite=True
        )
        return blob_name
    return _upload

@pytest.fixture
def list_container_blobs(blob_client):
    """Helper to list blobs in a container."""
    def _list(container_name: str):
        container_client = blob_client.get_container_client(container_name)
        return [b.name for b in container_client.list_blobs()]
    return _list
