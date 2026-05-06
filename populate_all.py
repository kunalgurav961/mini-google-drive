import os
import pathlib

files = {
    # ==========================
    # USERS APP
    # ==========================
    "apps/users/api/serializers.py": '''from rest_framework import serializers
from apps.users.models import User
from django.contrib.auth.password_validation import validate_password

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'quota_bytes', 'used_bytes']
        read_only_fields = ['id', 'quota_bytes', 'used_bytes']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ['email', 'username', 'password']
''',
    "apps/users/services/auth_service.py": '''from apps.users.models import User
from django.db import transaction

class AuthService:
    """Service for handling authentication logic and user provisioning."""
    
    @transaction.atomic
    def register_user(self, email: str, username: str, password: str) -> User:
        if User.objects.filter(email=email).exists():
            raise ValueError("User with this email already exists.")
            
        user = User.objects.create_user(
            email=email,
            username=username,
            password=password
        )
        # Here we could dispatch an event to create a root folder for the user
        return user
''',
    "apps/users/api/views.py": '''from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from .serializers import RegisterSerializer, UserSerializer
from apps.users.services.auth_service import AuthService

class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            auth_service = AuthService()
            try:
                user = auth_service.register_user(
                    email=serializer.validated_data['email'],
                    username=serializer.validated_data['username'],
                    password=serializer.validated_data['password']
                )
                return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
            except ValueError as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)
''',
    "apps/users/urls.py": '''from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .api.views import RegisterAPIView, ProfileAPIView

urlpatterns = [
    path('register/', RegisterAPIView.as_view(), name='register'),
    path('login/', TokenObtainPairView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('profile/', ProfileAPIView.as_view(), name='profile'),
]
''',

    # ==========================
    # FOLDERS APP
    # ==========================
    "apps/folders/api/serializers.py": '''from rest_framework import serializers
from apps.folders.models import Folder

class FolderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Folder
        fields = ['id', 'name', 'parent', 'created_at', 'updated_at']

class FolderCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Folder
        fields = ['name', 'parent']
''',
    "apps/folders/repositories/folder_repository.py": '''from typing import Optional
from django.db.models import QuerySet
from apps.folders.models import Folder

class FolderRepository:
    """Data Access Layer for Folders."""
    
    def get_by_id(self, folder_id: str, user_id: str) -> Optional[Folder]:
        try:
            return Folder.objects.get(id=folder_id, owner_id=user_id)
        except Folder.DoesNotExist:
            return None

    def create(self, **kwargs) -> Folder:
        return Folder.objects.create(**kwargs)

    def get_user_folders(self, user_id: str, parent_id: Optional[str] = None) -> QuerySet:
        return Folder.objects.filter(owner_id=user_id, parent_id=parent_id).order_by('name')
        
    def delete(self, folder_id: str, user_id: str) -> bool:
        folder = self.get_by_id(folder_id, user_id)
        if folder:
            folder.delete()
            return True
        return False
''',
    "apps/folders/services/folder_service.py": '''from apps.folders.repositories.folder_repository import FolderRepository
from core.exceptions.domain_exceptions import ResourceNotFoundException, DuplicateResourceException
from django.db import IntegrityError

class FolderService:
    """Domain logic for Folder management."""
    def __init__(self, repo: FolderRepository):
        self.repo = repo

    def create_folder(self, user, name: str, parent_id: str = None):
        try:
            return self.repo.create(name=name, owner=user, parent_id=parent_id)
        except IntegrityError:
            raise DuplicateResourceException("A folder with this name already exists in this location.")

    def get_directory_contents(self, user_id: str, parent_id: str = None):
        # In a real app, this would also query the FileRepository to mix folders and files
        folders = self.repo.get_user_folders(user_id, parent_id)
        return folders
''',
    "apps/folders/api/views.py": '''from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .serializers import FolderSerializer, FolderCreateSerializer
from apps.folders.services.folder_service import FolderService
from apps.folders.repositories.folder_repository import FolderRepository
from core.exceptions.domain_exceptions import DuplicateResourceException

class FolderListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        parent_id = request.query_params.get('parent')
        service = FolderService(FolderRepository())
        folders = service.get_directory_contents(request.user.id, parent_id)
        return Response(FolderSerializer(folders, many=True).data)

    def post(self, request):
        serializer = FolderCreateSerializer(data=request.data)
        if serializer.is_valid():
            service = FolderService(FolderRepository())
            try:
                folder = service.create_folder(
                    user=request.user,
                    name=serializer.validated_data['name'],
                    parent_id=serializer.validated_data.get('parent')
                )
                return Response(FolderSerializer(folder).data, status=status.HTTP_201_CREATED)
            except DuplicateResourceException as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
''',
    "apps/folders/urls.py": '''from django.urls import path
from .api.views import FolderListCreateAPIView

urlpatterns = [
    path('', FolderListCreateAPIView.as_view(), name='folder-list-create'),
]
''',

    # ==========================
    # SHARING APP
    # ==========================
    "apps/sharing/models.py": '''import uuid
from django.db import models

class ShareLink(models.Model):
    PERMISSION_CHOICES = (
        ('READ', 'Read Only'),
        ('WRITE', 'Read and Write'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    file = models.ForeignKey('storage.File', on_delete=models.CASCADE, null=True, blank=True)
    folder = models.ForeignKey('folders.Folder', on_delete=models.CASCADE, null=True, blank=True)
    created_by = models.ForeignKey('users.User', on_delete=models.CASCADE)
    token = models.CharField(max_length=64, unique=True)
    permission = models.CharField(max_length=10, choices=PERMISSION_CHOICES, default='READ')
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'sharing_links'

    def __str__(self):
        return f"ShareLink {self.token}"
''',

    # ==========================
    # ACTIVITY APP
    # ==========================
    "apps/activity/models.py": '''import uuid
from django.db import models

class ActivityLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('users.User', on_delete=models.CASCADE)
    action = models.CharField(max_length=50) # e.g., FILE_UPLOADED, FOLDER_CREATED
    target_id = models.CharField(max_length=100) # Generic ID for the resource
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'activity_logs'
        indexes = [
            models.Index(fields=['user', '-timestamp']),
        ]
''',
    "apps/activity/services/activity_service.py": '''from apps.activity.models import ActivityLog

class ActivityLogger:
    @staticmethod
    def log(user, action: str, target_id: str, ip_address: str = None):
        """Creates an audit log entry. Can be called asynchronously."""
        ActivityLog.objects.create(
            user=user,
            action=action,
            target_id=str(target_id),
            ip_address=ip_address
        )
''',

    # ==========================
    # CORE EXCEPTIONS & ROUTING
    # ==========================
    "core/exceptions/domain_exceptions.py": '''class DomainException(Exception):
    """Base class for all domain-specific exceptions."""
    pass

class ResourceNotFoundException(DomainException):
    pass

class DuplicateResourceException(DomainException):
    pass
''',
    "core/config/urls.py": '''from django.contrib import admin
from django.urls import path, include
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

schema_view = get_schema_view(
   openapi.Info(
      title="Mini Google Drive API",
      default_version='v1',
      description="Production-grade API for Cloud Storage",
   ),
   public=True,
   permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    
    # API endpoints
    path('api/v1/auth/', include('apps.users.urls')),
    path('api/v1/storage/', include('apps.storage.urls')),
    path('api/v1/folders/', include('apps.folders.urls')),
]
'''
}

for filepath, content in files.items():
    pathlib.Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w") as f:
        f.write(content)

print("All apps populated with views, services, repositories, and serializers.")
