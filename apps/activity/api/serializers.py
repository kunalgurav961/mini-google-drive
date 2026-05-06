"""
Serializers for the Activity API.
"""
from rest_framework import serializers
from apps.activity.models import ActivityLog


class ActivityLogSerializer(serializers.ModelSerializer):
    """Read-only serializer for activity log entries."""
    user_email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = ActivityLog
        fields = [
            'id', 'user_email', 'action', 'target_type',
            'target_id', 'target_name', 'ip_address', 'timestamp',
        ]
        read_only_fields = fields
