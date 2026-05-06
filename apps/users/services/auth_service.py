"""
Service for handling authentication and user provisioning logic.
"""
from django.db import transaction
from apps.users.models import User
from apps.users.repositories.user_repository import UserRepository


class AuthService:
    """Service for handling authentication logic and user provisioning."""

    def __init__(self, user_repo: UserRepository = None):
        self.user_repo = user_repo or UserRepository()

    @transaction.atomic
    def register_user(self, email: str, username: str, password: str) -> User:
        """
        Register a new user.
        Raises ValueError if email already exists.
        """
        if User.objects.filter(email=email).exists():
            raise ValueError("A user with this email already exists.")

        user = self.user_repo.create_user(
            email=email,
            username=username,
            password=password,
        )
        return user

    def get_user_profile(self, user_id: str) -> User:
        """Retrieve a user's profile by ID."""
        user = self.user_repo.get_by_id(user_id)
        if user is None:
            raise ValueError("User not found.")
        return user
