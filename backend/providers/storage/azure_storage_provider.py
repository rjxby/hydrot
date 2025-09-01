import logging
from typing import List
from io import BytesIO
from azure.storage.blob import BlobServiceClient
from backend.providers.storage.base_storage_provider import BaseStorageProvider

logger = logging.getLogger(__name__)

class AzureStorageProvider(BaseStorageProvider):
    def __init__(self, connection_string: str):
        self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        logger.info("AzureStorageProvider initialized")

    def download(self, container_name: str, blob_name: str) -> BytesIO:
        container_client = self.blob_service_client.get_container_client(container_name)
        blob_client = container_client.get_blob_client(blob_name)
        try:
            logger.debug("Downloading blob '%s' from container '%s' into memory", blob_name, container_name)
            downloader = blob_client.download_blob()
            data = downloader.readall()  # entire content in memory
            bio = BytesIO(data)
            bio.seek(0)
            logger.info("Downloaded blob '%s' into memory (%d bytes)", blob_name, len(data))
            return bio
        except Exception as e:
            logger.exception("Failed to download blob '%s' from container '%s': %s", blob_name, container_name, e)
            raise

    def upload(self, container_name: str, blob_name: str, data: BytesIO, overwrite: bool = True) -> None:
        container_client = self.blob_service_client.get_container_client(container_name)
        blob_client = container_client.get_blob_client(blob_name)
        try:
            logger.debug("Uploading blob '%s' to container '%s' from memory", blob_name, container_name)
            if isinstance(data, BytesIO):
                data.seek(0)
                payload = data.read()
            elif isinstance(data, (bytes, bytearray)):
                payload = bytes(data)
            else:
                raise TypeError("data must be bytes or io.BytesIO")

            # Upload the whole bytes object
            blob_client.upload_blob(payload, overwrite=overwrite)
            logger.info("Uploaded blob '%s' from memory (%d bytes)", blob_name, len(payload))
        except Exception as e:
            logger.exception("Failed to upload blob '%s' to container '%s': %s", blob_name, container_name, e)
            raise

    def list_files(self, container_name: str) -> List[str]:
        container_client = self.blob_service_client.get_container_client(container_name)
        try:
            files = [b.name for b in container_client.list_blobs()]
            logger.info("Found %d blobs in container '%s'", len(files), container_name)
            return files
        except Exception as e:
            logger.exception("Failed to list blobs in container '%s': %s", container_name, e)
            raise

    def create_container_if_not_exists(self, container_name: str) -> None:
        """Create a new container if it does not exist."""
        container_client = self.blob_service_client.get_container_client(container_name)
        try:
            if not container_client.exists():
                container_client.create_container()
            logger.info("Created container '%s'", container_name)
        except Exception as e:
            logger.exception("Failed to create container '%s': %s", container_name, e)
            raise
