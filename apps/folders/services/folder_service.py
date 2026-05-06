"""
Domain logic for Folder management.
"""
from django.db import IntegrityError

from apps.folders.repositories.folder_repository import FolderRepository
from apps.storage.repositories.file_repository import FileRepository
from core.exceptions.domain_exceptions import (
    ResourceNotFoundException,
    DuplicateResourceException,
)


class FolderService:
    """Business logic for folder operations."""

    def __init__(self, folder_repo: FolderRepository = None, file_repo: FileRepository = None):
        self.folder_repo = folder_repo or FolderRepository()
        self.file_repo = file_repo or FileRepository()

    def create_folder(self, user, name: str, parent_id: str = None):
        """Create a new folder. Raises on duplicate name in same parent."""
        # Validate parent exists if specified
        if parent_id:
            parent = self.folder_repo.get_by_id(parent_id, str(user.id))
            if not parent:
                raise ResourceNotFoundException("Parent folder not found.")

        try:
            return self.folder_repo.create(name=name, owner=user, parent_id=parent_id)
        except IntegrityError:
            raise DuplicateResourceException(
                "A folder with this name already exists in this location."
            )

    def get_directory_contents(self, user_id: str, parent_id: str = None):
        """
        Get the contents of a directory (folders and files).
        Returns a dict with 'folders' and 'files' querysets.
        """
        folders = self.folder_repo.get_user_folders(user_id, parent_id)
        files = self.file_repo.get_user_files(user_id, parent_id)
        return {
            'folders': folders,
            'files': files,
        }

    def get_folder(self, folder_id: str, user_id: str):
        """Get a single folder with its breadcrumb."""
        folder = self.folder_repo.get_by_id(folder_id, user_id)
        if not folder:
            raise ResourceNotFoundException("Folder not found.")
        return folder

    def rename_folder(self, folder_id: str, user_id: str, new_name: str):
        """Rename a folder."""
        folder = self.folder_repo.rename(folder_id, user_id, new_name)
        if not folder:
            raise ResourceNotFoundException("Folder not found.")
        return folder

    def delete_folder(self, folder_id: str, user_id: str) -> bool:
        """Delete a folder and all its contents."""
        result = self.folder_repo.delete(folder_id, user_id)
        if not result:
            raise ResourceNotFoundException("Folder not found.")
        return True

    def move_folder(self, folder_id: str, user_id: str, new_parent_id: str = None):
        """Move a folder to a new parent."""
        folder = self.folder_repo.move(folder_id, user_id, new_parent_id)
        if not folder:
            raise ResourceNotFoundException("Folder not found or invalid destination.")
        return folder

    def toggle_star(self, folder_id: str, user_id: str):
        """Toggle the starred status of a folder."""
        folder = self.folder_repo.toggle_star(folder_id, user_id)
        if not folder:
            raise ResourceNotFoundException("Folder not found.")
        return folder
