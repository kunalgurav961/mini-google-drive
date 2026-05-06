"""
Django admin configuration for the Activity app.
"""
from django.contrib import admin
from apps.activity.models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    """Admin interface for ActivityLog model."""
    list_display = ('user', 'action', 'target_type', 'target_name', 'ip_address', 'timestamp')
    list_filter = ('action', 'target_type')
    search_fields = ('user__email', 'target_name', 'target_id')
    ordering = ('-timestamp',)
    readonly_fields = ('id', 'timestamp')
