"""
Tests for the Storage app.
"""
import pytest
from io import BytesIO
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from apps.users.models import User
from apps.storage.models import File


@pytest.mark.django_db
class TestFileUpload(TestCase):
    """Test file upload endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.upload_url = '/api/v1/storage/upload/'
        self.user = User.objects.create_user(
            email='uploader@example.com',
            username='uploader',
            password='StrongPass123!',
        )
        self.client.force_authenticate(user=self.user)

    def test_upload_success(self):
        file_content = b'Hello, this is a test file content.'
        file = SimpleUploadedFile(
            'test.txt', file_content, content_type='text/plain'
        )
        response = self.client.post(
            self.upload_url, {'file': file}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'test.txt')
        self.assertEqual(response.data['size'], len(file_content))

    def test_upload_no_file(self):
        response = self.client.post(self.upload_url, {}, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_unauthenticated(self):
        self.client.force_authenticate(user=None)
        file = SimpleUploadedFile('test.txt', b'content', content_type='text/plain')
        response = self.client.post(
            self.upload_url, {'file': file}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


@pytest.mark.django_db
class TestFileOperations(TestCase):
    """Test file list, detail, rename, delete operations."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='fileops@example.com',
            username='fileops',
            password='StrongPass123!',
        )
        self.client.force_authenticate(user=self.user)
        self.file = File.objects.create(
            name='testfile.txt',
            original_name='testfile.txt',
            size=100,
            mime_type='text/plain',
            path=f'{self.user.id}/testfile.txt',
            owner=self.user,
        )

    def test_list_files(self):
        response = self.client.get('/api/v1/storage/files/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_get_file_detail(self):
        response = self.client.get(f'/api/v1/storage/files/{self.file.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'testfile.txt')

    def test_rename_file(self):
        response = self.client.patch(
            f'/api/v1/storage/files/{self.file.id}/',
            {'name': 'renamed.txt'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'renamed.txt')

    def test_delete_file(self):
        response = self.client.delete(f'/api/v1/storage/files/{self.file.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # File should now be in trash
        response = self.client.get('/api/v1/storage/trash/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_star_file(self):
        response = self.client.post(f'/api/v1/storage/files/{self.file.id}/star/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_starred'])

        # Toggle back
        response = self.client.post(f'/api/v1/storage/files/{self.file.id}/star/')
        self.assertFalse(response.data['is_starred'])
