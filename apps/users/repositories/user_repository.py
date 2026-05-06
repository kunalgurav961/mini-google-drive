"""
Data Access Layer (Repository Pattern) for Users.
"""
from typing import Optional
from apps.users.models import User


class UserRepository:
    """All database queries for User are isolated here."""

    def get_by_id(self, user_id: str) -> Optional[User]:
        try:
            return User.objects.get(id=user_id)
        except User.DoesNotExist:
            return None

    def get_by_email(self, email: str) -> Optional[User]:
        try:
            return User.objects.get(email=email)
        except User.DoesNotExist:
            return None

    def create_user(self, email: str, username: str, password: str) -> User:
        return User.objects.create_user(
            email=email,
            username=username,
            password=password,
        )

    def update_quota(self, user_id: str, used_bytes: int) -> bool:
        updated = User.objects.filter(id=user_id).update(used_bytes=used_bytes)
        return updated > 0
