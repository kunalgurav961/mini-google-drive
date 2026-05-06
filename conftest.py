"""
Pytest configuration for the Mini Google Drive project.
"""
import django
from django.conf import settings

# Ensure settings are configured before test collection
def pytest_configure():
    settings.DJANGO_SETTINGS_MODULE = 'core.config.settings'
    django.setup()
