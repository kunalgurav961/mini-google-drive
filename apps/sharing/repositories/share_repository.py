"""
Data Access Layer for Share Links.
"""
from typing import Optional
from django.db.models import QuerySet
from apps.sharing.models import ShareLink


class ShareRepository:
    """Repository for ShareLink CRUD operations."""

    def get_by_id(self, share_id: str) -> Optional[ShareLink]:
        try:
            return ShareLink.objects.select_related(
                'file', 'folder', 'created_by'
            ).get(id=share_id)
        except ShareLink.DoesNotExist:
            return None

    def get_by_token(self, token: str) -> Optional[ShareLink]:
        try:
            return ShareLink.objects.select_related(
                'file', 'folder', 'created_by'
            ).get(token=token, is_active=True)
        except ShareLink.DoesNotExist:
            return None

    def create(self, **kwargs) -> ShareLink:
        if 'token' not in kwargs:
            kwargs['token'] = ShareLink.generate_token()
        return ShareLink.objects.create(**kwargs)

    def get_user_shares(self, user_id: str) -> QuerySet:
        return ShareLink.objects.filter(
            created_by_id=user_id, is_active=True
        ).select_related('file', 'folder').order_by('-created_at')

    def deactivate(self, share_id: str, user_id: str) -> bool:
        try:
            link = ShareLink.objects.get(id=share_id, created_by_id=user_id)
            link.is_active = False
            link.save(update_fields=['is_active'])
            return True
        except ShareLink.DoesNotExist:
            return False
