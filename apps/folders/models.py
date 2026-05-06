"""
Folder model for hierarchical directory structure.
"""
import uuid
from django.db import models


class Folder(models.Model):
    """
    Represents a folder in the user's drive.
    Supports nested hierarchy via self-referential FK.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    owner = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='folders',
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
    )
    is_starred = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'storage_folders'
        unique_together = ('name', 'parent', 'owner')
        ordering = ['name']
        indexes = [
            models.Index(fields=['owner', 'parent']),
        ]

    def __str__(self):
        return self.name

    @property
    def breadcrumb(self) -> list:
        """Return the full path from root to this folder as a list of dicts."""
        path = []
        current = self
        while current is not None:
            path.insert(0, {'id': str(current.id), 'name': current.name})
            current = current.parent
        return path
