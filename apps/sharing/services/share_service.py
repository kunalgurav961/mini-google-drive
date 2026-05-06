"""
Business logic for sharing operations.
"""
from django.utils import timezone
from datetime import timedelta

from apps.sharing.repositories.share_repository import ShareRepository
from apps.sharing.models import ShareLink
from apps.storage.repositories.file_repository import FileRepository
from apps.folders.repositories.folder_repository import FolderRepository
from core.exceptions.domain_exceptions import (
    ResourceNotFoundException,
    PermissionDeniedException,
)


class SharingService:
    """Service for managing share links."""

    def __init__(
        self,
        share_repo: ShareRepository = None,
        file_repo: FileRepository = None,
        folder_repo: FolderRepository = None,
    ):
        self.share_repo = share_repo or ShareRepository()
        self.file_repo = file_repo or FileRepository()
        self.folder_repo = folder_repo or FolderRepository()

    def create_file_share(
        self, user, file_id: str, permission: str = 'READ',
        expires_hours: int = None,
    ) -> ShareLink:
        """Create a share link for a file."""
        file = self.file_repo.get_user_file(file_id, str(user.id))
        if not file:
            raise ResourceNotFoundException("File not found.")

        expires_at = None
        if expires_hours:
            expires_at = timezone.now() + timedelta(hours=expires_hours)

        return self.share_repo.create(
            file=file,
            created_by=user,
            permission=permission,
            expires_at=expires_at,
        )

    def create_folder_share(
        self, user, folder_id: str, permission: str = 'READ',
        expires_hours: int = None,
    ) -> ShareLink:
        """Create a share link for a folder."""
        folder = self.folder_repo.get_by_id(folder_id, str(user.id))
        if not folder:
            raise ResourceNotFoundException("Folder not found.")

        expires_at = None
        if expires_hours:
            expires_at = timezone.now() + timedelta(hours=expires_hours)

        return self.share_repo.create(
            folder=folder,
            created_by=user,
            permission=permission,
            expires_at=expires_at,
        )

    def access_share(self, token: str) -> ShareLink:
        """
        Access a shared resource via token.
        Returns the ShareLink if valid, raises otherwise.
        """
        link = self.share_repo.get_by_token(token)
        if not link:
            raise ResourceNotFoundException("Share link not found or has been revoked.")
        if not link.is_valid:
            raise PermissionDeniedException("This share link has expired.")
        return link

    def get_user_shares(self, user_id: str):
        """Get all active share links created by a user."""
        return self.share_repo.get_user_shares(user_id)

    def revoke_share(self, share_id: str, user_id: str) -> bool:
        """Revoke (deactivate) a share link."""
        result = self.share_repo.deactivate(share_id, user_id)
        if not result:
            raise ResourceNotFoundException("Share link not found.")
        return True
