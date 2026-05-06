"""
Django admin configuration for the Storage app.
"""
from django.contrib import admin
from apps.storage.models import File


@admin.register(File)
class FileAdmin(admin.ModelAdmin):
    """Admin interface for File model."""
    list_display = ('name', 'owner', 'size', 'mime_type', 'is_deleted', 'is_starred', 'created_at')
    list_filter = ('is_deleted', 'is_starred', 'mime_type')
    search_fields = ('name', 'original_name', 'owner__email')
    ordering = ('-created_at',)
    readonly_fields = ('id', 'created_at', 'updated_at', 'deleted_at')
