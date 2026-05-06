"""
Data Access Layer for Folders.
"""
from typing import Optional
from django.db.models import QuerySet
from apps.folders.models import Folder


class FolderRepository:
    """Repository for Folder CRUD operations."""

    def get_by_id(self, folder_id: str, user_id: str) -> Optional[Folder]:
        """Get a folder by ID owned by a specific user."""
        try:
            return Folder.objects.get(id=folder_id, owner_id=user_id)
        except Folder.DoesNotExist:
            return None

    def create(self, **kwargs) -> Folder:
        """Create a new folder."""
        return Folder.objects.create(**kwargs)

    def get_user_folders(self, user_id: str, parent_id: Optional[str] = None) -> QuerySet:
        """Get folders for a user at a given level."""
        qs = Folder.objects.filter(owner_id=user_id)
        if parent_id is not None:
            qs = qs.filter(parent_id=parent_id)
        else:
            qs = qs.filter(parent__isnull=True)  # Root level
        return qs.order_by('name')

    def delete(self, folder_id: str, user_id: str) -> bool:
        """Delete a folder and its contents (cascade)."""
        folder = self.get_by_id(folder_id, user_id)
        if folder:
            folder.delete()
            return True
        return False

    def rename(self, folder_id: str, user_id: str, new_name: str) -> Optional[Folder]:
        """Rename a folder."""
        folder = self.get_by_id(folder_id, user_id)
        if folder:
            folder.name = new_name
            folder.save(update_fields=['name', 'updated_at'])
            return folder
        return None

    def move(self, folder_id: str, user_id: str, new_parent_id: str = None) -> Optional[Folder]:
        """Move a folder to a new parent."""
        folder = self.get_by_id(folder_id, user_id)
        if folder:
            # Prevent moving a folder into itself or its descendants
            if new_parent_id:
                if str(folder.id) == new_parent_id:
                    return None
                # Check if new_parent is a descendant of folder
                current = self.get_by_id(new_parent_id, user_id)
                while current and current.parent_id:
                    if str(current.parent_id) == str(folder.id):
                        return None  # Would create a cycle
                    current = current.parent
            folder.parent_id = new_parent_id
            folder.save(update_fields=['parent_id', 'updated_at'])
            return folder
        return None

    def toggle_star(self, folder_id: str, user_id: str) -> Optional[Folder]:
        """Toggle starred status of a folder."""
        folder = self.get_by_id(folder_id, user_id)
        if folder:
            folder.is_starred = not folder.is_starred
            folder.save(update_fields=['is_starred', 'updated_at'])
            return folder
        return None

    def get_starred(self, user_id: str) -> QuerySet:
        """Get all starred folders."""
        return Folder.objects.filter(
            owner_id=user_id, is_starred=True
        ).order_by('name')
