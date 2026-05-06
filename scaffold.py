import os
import pathlib

# Directories
directories = [
    "apps/users/migrations", "apps/users/services", "apps/users/repositories", "apps/users/api",
    "apps/storage/migrations", "apps/storage/services", "apps/storage/repositories", "apps/storage/selectors", "apps/storage/api",
    "apps/sharing/migrations", "apps/sharing/services", "apps/sharing/repositories", "apps/sharing/api",
    "apps/folders/migrations", "apps/folders/services", "apps/folders/repositories", "apps/folders/api",
    "apps/activity/migrations", "apps/activity/services", "apps/activity/api",
    "apps/notifications/migrations", "apps/notifications/tasks", "apps/notifications/api",
    "apps/billing/migrations", "apps/billing/api",
    "apps/search/migrations", "apps/search/api",
    "core/config", "core/permissions", "core/security", "core/storage", 
    "core/middleware", "core/utils", "core/exceptions",
    "infrastructure/aws", "infrastructure/cache", "infrastructure/email", "infrastructure/monitoring",
    "tests/apps/users", "tests/apps/storage", "tests/core", "tests/infrastructure",
    ".github/workflows", "nginx"
]

for d in directories:
    pathlib.Path(d).mkdir(parents=True, exist_ok=True)
    # Add __init__.py to all python module dirs
    if not d.startswith(".github") and not d.startswith("nginx"):
        parts = pathlib.Path(d).parts
        for i in range(1, len(parts) + 1):
            init_path = pathlib.Path(*parts[:i]) / "__init__.py"
            init_path.touch(exist_ok=True)

# File contents
files = {
    "core/storage/provider.py": '''from abc import ABC, abstractmethod
from typing import IO, Iterator

class StorageProvider(ABC):
    """
    Abstract Base Class for storage providers (Strategy Pattern).
    Decouples core logic from actual storage engines (S3, Local, MinIO).
    """
    @abstractmethod
    def upload(self, file_path: str, file_stream: IO, content_type: str) -> str:
        pass

    @abstractmethod
    def delete(self, file_path: str) -> bool:
        pass

    @abstractmethod
    def generate_url(self, file_path: str, expires_in: int = 3600) -> str:
        pass

    @abstractmethod
    def stream(self, file_path: str) -> Iterator[bytes]:
        pass
''',
    "infrastructure/aws/s3_storage.py": '''import boto3
from typing import IO, Iterator
from core.storage.provider import StorageProvider
from django.conf import settings

class S3StorageProvider(StorageProvider):
    """
    AWS S3 implementation of the StorageProvider interface.
    """
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION
        )
        self.bucket = settings.AWS_STORAGE_BUCKET_NAME

    def upload(self, file_path: str, file_stream: IO, content_type: str) -> str:
        self.s3_client.upload_fileobj(
            file_stream, self.bucket, file_path,
            ExtraArgs={'ContentType': content_type}
        )
        return file_path

    def delete(self, file_path: str) -> bool:
        self.s3_client.delete_object(Bucket=self.bucket, Key=file_path)
        return True

    def generate_url(self, file_path: str, expires_in: int = 3600) -> str:
        return self.s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': self.bucket, 'Key': file_path},
            ExpiresIn=expires_in
        )

    def stream(self, file_path: str) -> Iterator[bytes]:
        response = self.s3_client.get_object(Bucket=self.bucket, Key=file_path)
        return response['Body'].iter_chunks()
''',
    "apps/storage/models.py": '''from django.db import models
import uuid

class BaseModel(models.Model):
    """
    Base model providing standard audit and soft-delete capabilities.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

class File(BaseModel):
    """
    Domain Model representing a File in the system.
    """
    name = models.CharField(max_length=255)
    original_name = models.CharField(max_length=255)
    size = models.BigIntegerField()
    mime_type = models.CharField(max_length=128)
    path = models.CharField(max_length=1024)
    # Relationships commented out for brevity, but exist conceptually
    # owner = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='files')
    # folder = models.ForeignKey('folders.Folder', on_delete=models.CASCADE, null=True, related_name='files')
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = 'storage_files'
        indexes = [
            models.Index(fields=['name']),
            # models.Index(fields=['owner', 'is_deleted']),
        ]

    def __str__(self):
        return self.name
''',
    "apps/storage/repositories/file_repository.py": '''from typing import Optional, List
from django.db.models import QuerySet
from apps.storage.models import File

class FileRepository:
    """
    Data Access Layer (Repository Pattern) for Files.
    All DB queries are isolated here. No DB logic in Services.
    """
    def get_by_id(self, file_id: str) -> Optional[File]:
        try:
            return File.objects.get(id=file_id, is_deleted=False)
        except File.DoesNotExist:
            return None

    def create(self, **kwargs) -> File:
        return File.objects.create(**kwargs)

    def soft_delete(self, file_id: str) -> bool:
        file = self.get_by_id(file_id)
        if file:
            file.is_deleted = True
            file.save(update_fields=['is_deleted'])
            return True
        return False

    def get_user_files(self, user_id: str) -> QuerySet:
        # Optimization: Use select_related if we need folder info
        return File.objects.filter(owner_id=user_id, is_deleted=False).order_by('-created_at')
''',
    "apps/storage/services/upload_service.py": '''from typing import IO
from django.db import transaction
from core.storage.provider import StorageProvider
from apps.storage.repositories.file_repository import FileRepository
from core.exceptions.storage_exceptions import QuotaExceededException

class FileUploadService:
    """
    Service Layer orchestrating the file upload process.
    Contains business logic independent of frameworks (views/controllers).
    """
    def __init__(self, storage_provider: StorageProvider, file_repo: FileRepository):
        self.storage_provider = storage_provider
        self.file_repo = file_repo

    @transaction.atomic
    def upload_file(self, user, file_stream: IO, filename: str, mime_type: str, size: int):
        # Business Rule 1: Validate quota
        # if not self._check_quota(user, size):
        #     raise QuotaExceededException("Storage quota exceeded")

        # Business Rule 2: Generate unique storage path
        storage_path = f"{user.id}/{filename}"

        # Business Rule 3: Upload to external storage
        self.storage_provider.upload(storage_path, file_stream, mime_type)

        # Business Rule 4: Persist domain model
        file_record = self.file_repo.create(
            name=filename,
            original_name=filename,
            size=size,
            mime_type=mime_type,
            path=storage_path,
            # owner=user
        )

        # Business Rule 5: Dispatch event for async processing (e.g. Activity Log, Virus Scan)
        # from apps.notifications.tasks import process_file_upload
        # process_file_upload.delay(file_record.id)

        return file_record
''',
    "apps/storage/api/views.py": '''from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from apps.storage.services.upload_service import FileUploadService
from infrastructure.aws.s3_storage import S3StorageProvider
from apps.storage.repositories.file_repository import FileRepository

class FileUploadAPIView(APIView):
    """
    API Presentation Layer.
    Translates HTTP requests into Service calls. NO BUSINESS LOGIC here.
    """
    # permission_classes = [IsAuthenticated]

    def post(self, request):
        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)

        # Dependency Injection (in production, use dependency-injector container)
        storage_provider = S3StorageProvider()
        file_repo = FileRepository()
        upload_service = FileUploadService(storage_provider, file_repo)

        try:
            file_record = upload_service.upload_file(
                user=request.user,
                file_stream=file_obj,
                filename=file_obj.name,
                mime_type=file_obj.content_type,
                size=file_obj.size
            )
            return Response({'id': file_record.id, 'name': file_record.name}, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
''',
    "core/config/celery.py": '''import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.config.settings')
app = Celery('minidrive')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
''',
    "core/exceptions/storage_exceptions.py": '''class StorageException(Exception):
    """Base exception for storage errors."""
    pass

class QuotaExceededException(StorageException):
    """Raised when a user exceeds their storage limits."""
    pass
''',
    "docker-compose.yml": '''version: '3.8'

services:
  api:
    build: .
    command: gunicorn core.config.wsgi:application --bind 0.0.0.0:8000 --workers 4 --threads 4
    volumes:
      - .:/app
    ports:
      - "8000:8000"
    environment:
      - DJANGO_SETTINGS_MODULE=core.config.settings
      - DATABASE_URL=postgres://user:password@db:5432/minidrive
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis

  celery_worker:
    build: .
    command: celery -A core.config worker -l info --concurrency=4
    volumes:
      - .:/app
    environment:
      - DJANGO_SETTINGS_MODULE=core.config.settings
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
      - db

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=minidrive
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
''',
    "Dockerfile": '''FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

WORKDIR /app

RUN apt-get update && apt-get install -y \\
    build-essential \\
    libpq-dev \\
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["gunicorn", "core.config.wsgi:application", "--bind", "0.0.0.0:8000"]
''',
    "requirements.txt": '''Django>=4.2,<5.0
djangorestframework
psycopg2-binary
celery
redis
boto3
gunicorn
django-cors-headers
drf-yasg
PyJWT
pytest-django
factory-boy
black
isort
flake8
mypy
''',
    ".github/workflows/ci.yml": '''name: CI Pipeline

on:
  push:
    branches: [ "main", "develop" ]
  pull_request:
    branches: [ "main", "develop" ]

jobs:
  lint-and-test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15-alpine
        env:
          POSTGRES_DB: minidrive_test
          POSTGRES_USER: user
          POSTGRES_PASSWORD: password
        ports:
          - 5432:5432
      redis:
        image: redis:7-alpine
        ports:
          - 6379:6379

    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      
      - name: Code Quality Checks
        run: |
          flake8 .
          black --check .
          isort --check-only .
          mypy apps/ core/
          
      - name: Run Pytest
        env:
          DATABASE_URL: postgres://user:password@localhost:5432/minidrive_test
          REDIS_URL: redis://localhost:6379/0
        run: |
          pytest --cov=apps --cov=core
'''
}

for filepath, content in files.items():
    pathlib.Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w") as f:
        f.write(content)

print("Scaffolding complete.")
