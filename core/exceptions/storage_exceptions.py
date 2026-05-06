"""
Storage-specific exceptions.
"""


class StorageException(Exception):
    """Base exception for storage-related errors."""
    pass


class QuotaExceededException(StorageException):
    """Raised when a user exceeds their storage quota."""
    pass


class FileUploadException(StorageException):
    """Raised when a file upload fails."""
    pass


class FileNotFoundException(StorageException):
    """Raised when a file is not found in the storage backend."""
    pass
