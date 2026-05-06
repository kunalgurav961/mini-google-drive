"""
Serializers for the Sharing API.
"""
from rest_framework import serializers
from apps.sharing.models import ShareLink


class ShareLinkSerializer(serializers.ModelSerializer):
    """Read serializer for share links."""
    is_expired = serializers.BooleanField(read_only=True)
    is_valid = serializers.BooleanField(read_only=True)
    file_name = serializers.CharField(source='file.name', read_only=True, default=None)
    folder_name = serializers.CharField(source='folder.name', read_only=True, default=None)
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)

    class Meta:
        model = ShareLink
        fields = [
            'id', 'token', 'permission', 'is_active',
            'is_expired', 'is_valid',
            'file', 'file_name', 'folder', 'folder_name',
            'created_by_email', 'expires_at', 'created_at',
        ]
        read_only_fields = fields


class CreateFileShareSerializer(serializers.Serializer):
    """Serializer for creating a file share link."""
    file_id = serializers.UUIDField(required=True)
    permission = serializers.ChoiceField(
        choices=['READ', 'WRITE'],
        default='READ',
    )
    expires_hours = serializers.IntegerField(
        required=False,
        allow_null=True,
        default=None,
        min_value=1,
        max_value=720,  # Max 30 days
    )


class CreateFolderShareSerializer(serializers.Serializer):
    """Serializer for creating a folder share link."""
    folder_id = serializers.UUIDField(required=True)
    permission = serializers.ChoiceField(
        choices=['READ', 'WRITE'],
        default='READ',
    )
    expires_hours = serializers.IntegerField(
        required=False,
        allow_null=True,
        default=None,
        min_value=1,
        max_value=720,
    )
