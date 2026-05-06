"""
Serializers for the Users API.
"""
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from apps.users.models import User


class UserSerializer(serializers.ModelSerializer):
    """Read-only serializer for user profile data."""
    remaining_quota = serializers.IntegerField(read_only=True)
    quota_usage_percent = serializers.FloatField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'username',
            'quota_bytes', 'used_bytes',
            'remaining_quota', 'quota_usage_percent',
            'avatar_url', 'date_joined',
        ]
        read_only_fields = fields


class RegisterSerializer(serializers.Serializer):
    """Serializer for user registration."""
    email = serializers.EmailField(required=True)
    username = serializers.CharField(required=True, min_length=3, max_length=150)
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
    )

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value
