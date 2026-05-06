"""
User API views — registration, profile, and quota.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.users.api.serializers import RegisterSerializer, UserSerializer
from apps.users.services.auth_service import AuthService


class RegisterAPIView(APIView):
    """POST /api/v1/auth/register/ — Create a new user account."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            auth_service = AuthService()
            try:
                user = auth_service.register_user(
                    email=serializer.validated_data['email'],
                    username=serializer.validated_data['username'],
                    password=serializer.validated_data['password'],
                )
                return Response(
                    {
                        'message': 'Registration successful.',
                        'user': UserSerializer(user).data,
                    },
                    status=status.HTTP_201_CREATED,
                )
            except ValueError as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProfileAPIView(APIView):
    """GET /api/v1/auth/profile/ — Get the authenticated user's profile."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        """Update profile fields (username, avatar_url)."""
        user = request.user
        username = request.data.get('username')
        avatar_url = request.data.get('avatar_url')

        if username:
            user.username = username
        if avatar_url is not None:
            user.avatar_url = avatar_url

        user.save()
        return Response(UserSerializer(user).data)
