"""
Abstract Base Class for storage providers (Strategy Pattern).
Decouples core logic from actual storage engines (S3, Local, MinIO).
"""
from abc import ABC, abstractmethod
from typing import IO, Iterator, Optional


class StorageProvider(ABC):
    """
    Storage provider interface.
    All concrete implementations must implement these methods.
    """

    @abstractmethod
    def upload(self, file_path: str, file_stream: IO, content_type: str) -> str:
        """
        Upload a file to storage.

        Args:
            file_path: The destination path/key in storage.
            file_stream: The file-like object to upload.
            content_type: MIME type of the file.

        Returns:
            The storage path/key of the uploaded file.
        """
        pass

    @abstractmethod
    def delete(self, file_path: str) -> bool:
        """
        Delete a file from storage.

        Returns:
            True if deletion succeeded.
        """
        pass

    @abstractmethod
    def download(self, file_path: str) -> IO:
        """
        Download / open a file for reading.

        Returns:
            A file-like object with the file contents.
        """
        pass

    @abstractmethod
    def generate_url(self, file_path: str, expires_in: int = 3600) -> str:
        """
        Generate a URL to access the file.

        Args:
            file_path: The storage path/key.
            expires_in: URL expiration in seconds (for signed URLs).

        Returns:
            A URL string.
        """
        pass

    @abstractmethod
    def exists(self, file_path: str) -> bool:
        """Check whether a file exists in storage."""
        pass

    @abstractmethod
    def get_size(self, file_path: str) -> Optional[int]:
        """Return the size in bytes, or None if file not found."""
        pass
