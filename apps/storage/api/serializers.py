"""
Serializers for the Storage API.
"""
from rest_framework import serializers
from apps.storage.models import File


class FileSerializer(serializers.ModelSerializer):
    """Read-only serializer for file metadata."""
    extension = serializers.CharField(read_only=True)
    owner_email = serializers.EmailField(source='owner.email', read_only=True)
    folder_name = serializers.CharField(source='folder.name', read_only=True, default=None)

    class Meta:
        model = File
        fields = [
            'id', 'name', 'original_name', 'size', 'mime_type',
            'path', 'extension', 'version', 'is_starred',
            'owner_email', 'folder', 'folder_name',
            'created_at', 'updated_at',
        ]
        read_only_fields = fields


class FileUploadSerializer(serializers.Serializer):
    """Serializer for file upload requests."""
    file = serializers.FileField(required=True)
    folder = serializers.UUIDField(required=False, allow_null=True, default=None)

    def validate_file(self, value):
        # 100 MB max file size
        max_size = 100 * 1024 * 1024
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File size exceeds the maximum limit of 100 MB."
            )
        return value


class FileRenameSerializer(serializers.Serializer):
    """Serializer for file rename requests."""
    name = serializers.CharField(required=True, max_length=255, min_length=1)


class FileMoveSerializer(serializers.Serializer):
    """Serializer for file move requests."""
    folder = serializers.UUIDField(required=False, allow_null=True, default=None)


class TrashFileSerializer(serializers.ModelSerializer):
    """Serializer for files in trash view."""
    extension = serializers.CharField(read_only=True)

    class Meta:
        model = File
        fields = [
            'id', 'name', 'original_name', 'size', 'mime_type',
            'extension', 'deleted_at',
        ]
        read_only_fields = fields
