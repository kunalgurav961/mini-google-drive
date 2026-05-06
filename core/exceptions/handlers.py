"""
Custom exception handler for DRF that maps domain exceptions to HTTP responses.
"""
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

from core.exceptions.domain_exceptions import (
    ResourceNotFoundException,
    DuplicateResourceException,
    PermissionDeniedException,
)
from core.exceptions.storage_exceptions import (
    QuotaExceededException,
    StorageException,
)


def custom_exception_handler(exc, context):
    """
    Maps domain-level exceptions to appropriate HTTP responses.
    Falls back to DRF's default handler for standard exceptions.
    """
    # Try DRF's default handler first
    response = exception_handler(exc, context)

    if response is not None:
        return response

    # Map domain exceptions to HTTP statuses
    if isinstance(exc, ResourceNotFoundException):
        return Response(
            {'error': str(exc), 'code': 'NOT_FOUND'},
            status=status.HTTP_404_NOT_FOUND,
        )

    if isinstance(exc, DuplicateResourceException):
        return Response(
            {'error': str(exc), 'code': 'DUPLICATE'},
            status=status.HTTP_409_CONFLICT,
        )

    if isinstance(exc, PermissionDeniedException):
        return Response(
            {'error': str(exc), 'code': 'FORBIDDEN'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if isinstance(exc, QuotaExceededException):
        return Response(
            {'error': str(exc), 'code': 'QUOTA_EXCEEDED'},
            status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        )

    if isinstance(exc, StorageException):
        return Response(
            {'error': str(exc), 'code': 'STORAGE_ERROR'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Unhandled exceptions — return 500
    return Response(
        {'error': 'An unexpected error occurred.', 'code': 'INTERNAL_ERROR'},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
