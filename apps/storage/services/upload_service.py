"""
Service Layer orchestrating file operations.
Contains business logic independent of frameworks (views/controllers).
"""
import logging
from typing import IO, Optional

from django.db import transaction

from core.storage.factory import get_storage_provider
from core.utils.helpers import generate_unique_filename, get_storage_path
from core.exceptions.storage_exceptions import QuotaExceededException
from core.exceptions.domain_exceptions import ResourceNotFoundException
from apps.storage.repositories.file_repository import FileRepository
from apps.storage.models import File

logger = logging.getLogger(__name__)


class FileUploadService:
    """
    Service Layer orchestrating the file upload process.
    Contains business logic independent of frameworks.
    """

    def __init__(self, file_repo: FileRepository = None):
        self.storage = get_storage_provider()
        self.file_repo = file_repo or FileRepository()

    @transaction.atomic
    def upload_file(
        self, user, file_stream: IO, filename: str,
        mime_type: str, size: int, folder_id: str = None,
    ) -> File:
        """
        Upload a file: validate quota, store to backend, persist metadata.
        """
        # Business Rule 1: Validate storage quota
        if not user.can_upload(size):
            raise QuotaExceededException(
                f"Storage quota exceeded. You have {user.remaining_quota} bytes remaining "
                f"but the file is {size} bytes."
            )

        # Business Rule 2: Generate unique storage path
        unique_name = generate_unique_filename(filename)
        storage_path = get_storage_path(str(user.id), filename=unique_name)

        # Business Rule 3: Upload to storage backend
        self.storage.upload(storage_path, file_stream, mime_type)

        # Business Rule 4: Persist file metadata
        file_record = self.file_repo.create(
            name=filename,
            original_name=filename,
            size=size,
            mime_type=mime_type,
            path=storage_path,
            owner=user,
            folder_id=folder_id,
        )

        # Business Rule 5: Update user's used quota
        user.consume_quota(size)

        logger.info(f"File uploaded: {filename} ({size} bytes) by {user.email}")
        return file_record


class FileService:
    """
    Service for general file operations (download, delete, rename, move, etc.).
    """

    def __init__(self, file_repo: FileRepository = None):
        self.storage = get_storage_provider()
        self.file_repo = file_repo or FileRepository()

    def get_file(self, file_id: str, user_id: str) -> File:
        """Get a file owned by the user."""
        file = self.file_repo.get_user_file(file_id, user_id)
        if not file:
            raise ResourceNotFoundException("File not found.")
        return file

    def download_file(self, file_id: str, user_id: str):
        """Download a file — returns (file_record, file_stream)."""
        file = self.get_file(file_id, user_id)
        file_stream = self.storage.download(file.path)
        return file, file_stream

    @transaction.atomic
    def delete_file(self, file_id: str, user_id: str) -> bool:
        """Soft-delete a file (move to trash)."""
        result = self.file_repo.soft_delete(file_id, user_id)
        if not result:
            raise ResourceNotFoundException("File not found.")
        return True

    @transaction.atomic
    def restore_file(self, file_id: str, user_id: str) -> File:
        """Restore a file from trash."""
        file = self.file_repo.restore(file_id, user_id)
        if not file:
            raise ResourceNotFoundException("File not found in trash.")
        return file

    @transaction.atomic
    def permanent_delete(self, file_id: str, user_id: str) -> bool:
        """Permanently delete a file and release quota."""
        file = self.file_repo.permanent_delete(file_id, user_id)
        if not file:
            raise ResourceNotFoundException("File not found.")

        # Delete from storage backend
        self.storage.delete(file.path)

        # Release quota
        file.owner.release_quota(file.size)

        logger.info(f"File permanently deleted: {file.name} by user {user_id}")
        return True

    def rename_file(self, file_id: str, user_id: str, new_name: str) -> File:
        """Rename a file."""
        file = self.file_repo.rename_file(file_id, user_id, new_name)
        if not file:
            raise ResourceNotFoundException("File not found.")
        return file

    def move_file(self, file_id: str, user_id: str, folder_id: str = None) -> File:
        """Move a file to a different folder."""
        file = self.file_repo.move_file(file_id, user_id, folder_id)
        if not file:
            raise ResourceNotFoundException("File not found.")
        return file

    def toggle_star(self, file_id: str, user_id: str) -> File:
        """Toggle the starred status of a file."""
        file = self.file_repo.toggle_star(file_id, user_id)
        if not file:
            raise ResourceNotFoundException("File not found.")
        return file

    def get_user_files(self, user_id: str, folder_id: str = None):
        """Get all files for a user, optionally filtered by folder."""
        return self.file_repo.get_user_files(user_id, folder_id)

    def get_trash(self, user_id: str):
        """Get all files in user's trash."""
        return self.file_repo.get_user_trash(user_id)

    def get_starred(self, user_id: str):
        """Get all starred files."""
        return self.file_repo.get_starred(user_id)

    def search_files(self, user_id: str, query: str):
        """Search files by name."""
        return self.file_repo.search(user_id, query)
