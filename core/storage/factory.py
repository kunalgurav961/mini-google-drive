"""
Factory function to get the configured storage provider.
"""
from django.conf import settings
from core.storage.provider import StorageProvider


def get_storage_provider() -> StorageProvider:
    """
    Returns the storage provider based on the STORAGE_PROVIDER setting.
    Acts as a simple factory / service locator.
    """
    provider = getattr(settings, 'STORAGE_PROVIDER', 'local')

    if provider == 's3':
        from infrastructure.aws.s3_storage import S3StorageProvider
        return S3StorageProvider()
    else:
        from core.storage.local_storage import LocalStorageProvider
        return LocalStorageProvider()
