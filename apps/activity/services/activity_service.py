"""
Service for creating and querying activity logs.
"""
from apps.activity.models import ActivityLog


class ActivityLogger:
    """
    Creates audit log entries.
    Can be called synchronously or asynchronously via Celery.
    """

    @staticmethod
    def log(user, action: str, target_type: str, target_id: str,
            target_name: str = '', ip_address: str = None):
        """
        Create an audit log entry.

        Args:
            user: The User instance performing the action.
            action: Action type (e.g., 'FILE_UPLOADED').
            target_type: Type of target ('file', 'folder', 'share').
            target_id: UUID of the target resource.
            target_name: Human-readable name of the target.
            ip_address: Client IP address.
        """
        ActivityLog.objects.create(
            user=user,
            action=action,
            target_type=target_type,
            target_id=str(target_id),
            target_name=target_name,
            ip_address=ip_address,
        )

    @staticmethod
    def get_user_activity(user_id: str, limit: int = 50):
        """Get recent activity for a user."""
        return ActivityLog.objects.filter(
            user_id=user_id
        ).order_by('-timestamp')[:limit]

    @staticmethod
    def get_resource_activity(target_id: str, limit: int = 50):
        """Get activity for a specific resource."""
        return ActivityLog.objects.filter(
            target_id=str(target_id)
        ).order_by('-timestamp')[:limit]
