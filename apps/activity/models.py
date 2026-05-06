"""
Activity logging model for audit trail.
"""
import uuid
from django.db import models


class ActivityLog(models.Model):
    """
    Records user actions for audit and activity feed purposes.
    """
    ACTION_CHOICES = (
        ('FILE_UPLOADED', 'File Uploaded'),
        ('FILE_DOWNLOADED', 'File Downloaded'),
        ('FILE_DELETED', 'File Deleted'),
        ('FILE_RESTORED', 'File Restored'),
        ('FILE_STARRED', 'File Starred'),
        ('FILE_RENAMED', 'File Renamed'),
        ('FILE_MOVED', 'File Moved'),
        ('FOLDER_CREATED', 'Folder Created'),
        ('FOLDER_DELETED', 'Folder Deleted'),
        ('FOLDER_RENAMED', 'Folder Renamed'),
        ('SHARE_CREATED', 'Share Link Created'),
        ('SHARE_REVOKED', 'Share Link Revoked'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='activities',
    )
    action = models.CharField(max_length=50, choices=ACTION_CHOICES)
    target_type = models.CharField(
        max_length=20,
        help_text="Type of target resource (file, folder, share).",
    )
    target_id = models.CharField(max_length=100, help_text="UUID of the target resource.")
    target_name = models.CharField(max_length=255, blank=True, default='')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'activity_logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['action']),
        ]

    def __str__(self):
        return f"{self.user} — {self.action} — {self.target_name}"
