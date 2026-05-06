"""
Storage models — File and FileVersion.
"""
import uuid
from django.db import models
from django.utils import timezone


class BaseModel(models.Model):
    """
    Base model providing standard audit and soft-delete capabilities.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        """Mark this object as deleted without removing from DB."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at', 'updated_at'])

    def restore(self):
        """Restore a soft-deleted object."""
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=['is_deleted', 'deleted_at', 'updated_at'])


class File(BaseModel):
    """
    Domain model representing a file stored in the system.
    """
    name = models.CharField(max_length=255, help_text="Display name of the file.")
    original_name = models.CharField(max_length=255, help_text="Original upload filename.")
    size = models.BigIntegerField(help_text="File size in bytes.")
    mime_type = models.CharField(max_length=128)
    path = models.CharField(max_length=1024, help_text="Storage backend path/key.")
    owner = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='files',
    )
    folder = models.ForeignKey(
        'folders.Folder',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='files',
    )
    version = models.PositiveIntegerField(default=1)
    is_starred = models.BooleanField(default=False)

    class Meta:
        db_table = 'storage_files'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['owner', 'is_deleted']),
            models.Index(fields=['folder', 'is_deleted']),
            models.Index(fields=['mime_type']),
        ]

    def __str__(self):
        return self.name

    @property
    def extension(self) -> str:
        """Return the file extension (e.g., '.pdf')."""
        import os
        _, ext = os.path.splitext(self.original_name)
        return ext.lower()
