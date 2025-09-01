from abc import ABC, abstractmethod
from typing import List
from io import BytesIO

from backend.providers.base_provider import BaseProvider

class BaseStorageProvider(BaseProvider, ABC):
    def __init__(self, name: str):
        super().__init__(name)

    @abstractmethod
    def download(self, container_name: str, blob_name: str) -> BytesIO:
        """Download entire blob into memory and return a BytesIO."""
        raise NotImplementedError

    @abstractmethod
    def upload(self, container_name: str, blob_name: str, data: BytesIO, overwrite: bool = True) -> None:
        """Upload bytes or BytesIO (reads everything into memory)."""
        raise NotImplementedError

    @abstractmethod
    def list_files(self, container_name: str) -> List[str]:
        raise NotImplementedError

    @abstractmethod
    def create_container_if_not_exists(self, container_name: str) -> None:
        """Create a new container if it does not exist."""
        raise NotImplementedError
