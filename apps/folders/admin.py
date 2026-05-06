"""
Django admin configuration for the Folders app.
"""
from django.contrib import admin
from apps.folders.models import Folder


@admin.register(Folder)
class FolderAdmin(admin.ModelAdmin):
    """Admin interface for Folder model."""
    list_display = ('name', 'owner', 'parent', 'is_starred', 'created_at')
    list_filter = ('is_starred',)
    search_fields = ('name', 'owner__email')
    ordering = ('name',)
    readonly_fields = ('id', 'created_at', 'updated_at')
