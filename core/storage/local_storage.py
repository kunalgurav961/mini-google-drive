"""
Local filesystem storage provider for development.
Stores files under MEDIA_ROOT/uploads/<user_id>/...
"""
import os
import shutil
from io import BytesIO
from typing import IO, Optional

from django.conf import settings

from core.storage.provider import StorageProvider
from core.exceptions.storage_exceptions import FileNotFoundException


class LocalStorageProvider(StorageProvider):
    """
    Stores files on the local filesystem.
    Suitable for development and single-server deployments.
    """

    def __init__(self):
        self.root = str(settings.LOCAL_STORAGE_ROOT)
        os.makedirs(self.root, exist_ok=True)

    def _full_path(self, file_path: str) -> str:
        return os.path.join(self.root, file_path)

    def upload(self, file_path: str, file_stream: IO, content_type: str) -> str:
        full_path = self._full_path(file_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        with open(full_path, 'wb') as dest:
            # Handle Django UploadedFile (has chunks()) and regular file objects
            if hasattr(file_stream, 'chunks'):
                for chunk in file_stream.chunks():
                    dest.write(chunk)
            else:
                shutil.copyfileobj(file_stream, dest)

        return file_path

    def delete(self, file_path: str) -> bool:
        full_path = self._full_path(file_path)
        if os.path.exists(full_path):
            os.remove(full_path)
            return True
        return False

    def download(self, file_path: str) -> IO:
        full_path = self._full_path(file_path)
        if not os.path.exists(full_path):
            raise FileNotFoundException(f"File not found: {file_path}")
        return open(full_path, 'rb')

    def generate_url(self, file_path: str, expires_in: int = 3600) -> str:
        """For local storage, return the media URL path."""
        return f"{settings.MEDIA_URL}uploads/{file_path}"

    def exists(self, file_path: str) -> bool:
        return os.path.exists(self._full_path(file_path))

    def get_size(self, file_path: str) -> Optional[int]:
        full_path = self._full_path(file_path)
        if os.path.exists(full_path):
            return os.path.getsize(full_path)
        return None
