"""
User model with storage quota tracking.
"""
import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """
    Custom User model with UUID primary key and storage quota management.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    quota_bytes = models.BigIntegerField(
        default=15 * 1024 * 1024 * 1024,  # 15 GB default
        help_text="Total storage quota in bytes.",
    )
    used_bytes = models.BigIntegerField(
        default=0,
        help_text="Bytes currently used by the user.",
    )
    avatar_url = models.URLField(blank=True, default='')

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'users'
        indexes = [
            models.Index(fields=['email']),
        ]

    def __str__(self):
        return self.email

    @property
    def remaining_quota(self) -> int:
        """Bytes remaining in the user's storage quota."""
        return max(0, self.quota_bytes - self.used_bytes)

    @property
    def quota_usage_percent(self) -> float:
        """Percentage of quota used (0-100)."""
        if self.quota_bytes == 0:
            return 100.0
        return round((self.used_bytes / self.quota_bytes) * 100, 2)

    def can_upload(self, file_size: int) -> bool:
        """Check if user has enough quota for a file of the given size."""
        return self.used_bytes + file_size <= self.quota_bytes

    def consume_quota(self, size: int):
        """Add size to used_bytes. Should be called in a transaction."""
        self.used_bytes += size
        self.save(update_fields=['used_bytes'])

    def release_quota(self, size: int):
        """Release size from used_bytes. Should be called in a transaction."""
        self.used_bytes = max(0, self.used_bytes - size)
        self.save(update_fields=['used_bytes'])
