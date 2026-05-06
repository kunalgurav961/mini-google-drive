"""
Sharing models — ShareLink for public/private file/folder sharing.
"""
import uuid
import secrets
from django.db import models
from django.utils import timezone


class ShareLink(models.Model):
    """
    Represents a shareable link to a file or folder.
    """
    PERMISSION_CHOICES = (
        ('READ', 'Read Only'),
        ('WRITE', 'Read and Write'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    file = models.ForeignKey(
        'storage.File',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='share_links',
    )
    folder = models.ForeignKey(
        'folders.Folder',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='share_links',
    )
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='shared_links',
    )
    token = models.CharField(max_length=64, unique=True, db_index=True)
    permission = models.CharField(max_length=10, choices=PERMISSION_CHOICES, default='READ')
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'sharing_links'
        indexes = [
            models.Index(fields=['token']),
            models.Index(fields=['created_by']),
        ]

    def __str__(self):
        return f"ShareLink {self.token[:8]}..."

    @property
    def is_expired(self) -> bool:
        """Check if this share link has expired."""
        if self.expires_at is None:
            return False
        return timezone.now() > self.expires_at

    @property
    def is_valid(self) -> bool:
        """Check if this share link is valid (active and not expired)."""
        return self.is_active and not self.is_expired

    @staticmethod
    def generate_token() -> str:
        """Generate a cryptographically secure share token."""
        return secrets.token_urlsafe(32)
