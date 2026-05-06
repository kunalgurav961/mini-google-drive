"""
Django admin configuration for the Sharing app.
"""
from django.contrib import admin
from apps.sharing.models import ShareLink


@admin.register(ShareLink)
class ShareLinkAdmin(admin.ModelAdmin):
    """Admin interface for ShareLink model."""
    list_display = ('token_short', 'created_by', 'permission', 'is_active', 'expires_at', 'created_at')
    list_filter = ('permission', 'is_active')
    search_fields = ('token', 'created_by__email')
    ordering = ('-created_at',)
    readonly_fields = ('id', 'token', 'created_at')

    def token_short(self, obj):
        return obj.token[:12] + '...'
    token_short.short_description = 'Token'
