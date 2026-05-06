"""
Data Access Layer (Repository Pattern) for Files.
All DB queries are isolated here. No DB logic in Services.
"""
from typing import Optional, List
from django.db.models import QuerySet, Q
from apps.storage.models import File


class FileRepository:
    """Repository for File CRUD operations."""

    def get_by_id(self, file_id: str, include_deleted: bool = False) -> Optional[File]:
        """Get a file by ID, optionally including soft-deleted files."""
        try:
            qs = File.objects.select_related('owner', 'folder')
            if not include_deleted:
                qs = qs.filter(is_deleted=False)
            return qs.get(id=file_id)
        except File.DoesNotExist:
            return None

    def get_user_file(self, file_id: str, user_id: str) -> Optional[File]:
        """Get a specific file owned by a user."""
        try:
            return File.objects.get(id=file_id, owner_id=user_id, is_deleted=False)
        except File.DoesNotExist:
            return None

    def create(self, **kwargs) -> File:
        """Create a new file record."""
        return File.objects.create(**kwargs)

    def soft_delete(self, file_id: str, user_id: str) -> bool:
        """Soft-delete a file owned by a user."""
        file = self.get_user_file(file_id, user_id)
        if file:
            file.soft_delete()
            return True
        return False

    def restore(self, file_id: str, user_id: str) -> Optional[File]:
        """Restore a soft-deleted file."""
        try:
            file = File.objects.get(id=file_id, owner_id=user_id, is_deleted=True)
            file.restore()
            return file
        except File.DoesNotExist:
            return None

    def permanent_delete(self, file_id: str, user_id: str) -> Optional[File]:
        """Permanently delete a file. Returns the file object before deletion for cleanup."""
        try:
            file = File.objects.get(id=file_id, owner_id=user_id)
            file_copy = file
            file.delete()
            return file_copy
        except File.DoesNotExist:
            return None

    def get_user_files(self, user_id: str, folder_id: str = None) -> QuerySet:
        """Get all active files for a user, optionally in a specific folder."""
        qs = File.objects.filter(owner_id=user_id, is_deleted=False)
        if folder_id is not None:
            qs = qs.filter(folder_id=folder_id)
        else:
            qs = qs.filter(folder__isnull=True)  # Root level
        return qs.order_by('-created_at')

    def get_user_trash(self, user_id: str) -> QuerySet:
        """Get all soft-deleted files for a user (trash)."""
        return File.objects.filter(
            owner_id=user_id, is_deleted=True
        ).order_by('-deleted_at')

    def get_starred(self, user_id: str) -> QuerySet:
        """Get all starred files for a user."""
        return File.objects.filter(
            owner_id=user_id, is_starred=True, is_deleted=False
        ).order_by('-updated_at')

    def search(self, user_id: str, query: str) -> QuerySet:
        """Search files by name or original_name."""
        return File.objects.filter(
            owner_id=user_id,
            is_deleted=False,
        ).filter(
            Q(name__icontains=query) | Q(original_name__icontains=query)
        ).order_by('-updated_at')

    def toggle_star(self, file_id: str, user_id: str) -> Optional[File]:
        """Toggle the starred status of a file."""
        file = self.get_user_file(file_id, user_id)
        if file:
            file.is_starred = not file.is_starred
            file.save(update_fields=['is_starred', 'updated_at'])
            return file
        return None

    def move_file(self, file_id: str, user_id: str, folder_id: str = None) -> Optional[File]:
        """Move a file to a different folder (or root if folder_id is None)."""
        file = self.get_user_file(file_id, user_id)
        if file:
            file.folder_id = folder_id
            file.save(update_fields=['folder_id', 'updated_at'])
            return file
        return None

    def rename_file(self, file_id: str, user_id: str, new_name: str) -> Optional[File]:
        """Rename a file."""
        file = self.get_user_file(file_id, user_id)
        if file:
            file.name = new_name
            file.save(update_fields=['name', 'updated_at'])
            return file
        return None

    def get_total_used_bytes(self, user_id: str) -> int:
        """Calculate total bytes used by a user's active files."""
        from django.db.models import Sum
        result = File.objects.filter(
            owner_id=user_id, is_deleted=False
        ).aggregate(total=Sum('size'))
        return result['total'] or 0
