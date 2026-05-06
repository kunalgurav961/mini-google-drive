"""
Serializers for the Folders API.
"""
from rest_framework import serializers
from apps.folders.models import Folder


class FolderSerializer(serializers.ModelSerializer):
    """Read serializer for folder data."""
    breadcrumb = serializers.ListField(read_only=True)
    children_count = serializers.SerializerMethodField()
    files_count = serializers.SerializerMethodField()

    class Meta:
        model = Folder
        fields = [
            'id', 'name', 'parent', 'is_starred',
            'breadcrumb', 'children_count', 'files_count',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'breadcrumb', 'children_count', 'files_count', 'created_at', 'updated_at']

    def get_children_count(self, obj):
        return obj.children.count()

    def get_files_count(self, obj):
        return obj.files.filter(is_deleted=False).count()


class FolderCreateSerializer(serializers.Serializer):
    """Serializer for folder creation."""
    name = serializers.CharField(required=True, max_length=255, min_length=1)
    parent = serializers.UUIDField(required=False, allow_null=True, default=None)


class FolderRenameSerializer(serializers.Serializer):
    """Serializer for folder rename."""
    name = serializers.CharField(required=True, max_length=255, min_length=1)


class FolderMoveSerializer(serializers.Serializer):
    """Serializer for folder move."""
    parent = serializers.UUIDField(required=False, allow_null=True, default=None)
