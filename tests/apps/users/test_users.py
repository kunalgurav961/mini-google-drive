"""
Tests for the Users app.
"""
import pytest
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from apps.users.models import User


@pytest.mark.django_db
class TestUserRegistration(TestCase):
    """Test user registration endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.register_url = '/api/v1/auth/register/'

    def test_register_success(self):
        data = {
            'email': 'test@example.com',
            'username': 'testuser',
            'password': 'StrongPass123!',
        }
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['email'], 'test@example.com')

    def test_register_duplicate_email(self):
        User.objects.create_user(
            email='existing@example.com',
            username='existing',
            password='Pass123!',
        )
        data = {
            'email': 'existing@example.com',
            'username': 'newuser',
            'password': 'StrongPass123!',
        }
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_weak_password(self):
        data = {
            'email': 'test@example.com',
            'username': 'testuser',
            'password': '123',
        }
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


@pytest.mark.django_db
class TestUserLogin(TestCase):
    """Test JWT login endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.login_url = '/api/v1/auth/login/'
        self.user = User.objects.create_user(
            email='login@example.com',
            username='loginuser',
            password='StrongPass123!',
        )

    def test_login_success(self):
        data = {'email': 'login@example.com', 'password': 'StrongPass123!'}
        response = self.client.post(self.login_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_wrong_password(self):
        data = {'email': 'login@example.com', 'password': 'wrongpass'}
        response = self.client.post(self.login_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


@pytest.mark.django_db
class TestUserProfile(TestCase):
    """Test profile endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.profile_url = '/api/v1/auth/profile/'
        self.user = User.objects.create_user(
            email='profile@example.com',
            username='profileuser',
            password='StrongPass123!',
        )
        self.client.force_authenticate(user=self.user)

    def test_get_profile(self):
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'profile@example.com')

    def test_profile_unauthenticated(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
