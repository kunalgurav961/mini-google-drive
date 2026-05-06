"""
Domain-level exceptions for business rule violations.
These are framework-agnostic and get mapped to HTTP responses by the exception handler.
"""


class DomainException(Exception):
    """Base class for all domain-specific exceptions."""
    pass


class ResourceNotFoundException(DomainException):
    """Raised when a requested resource does not exist."""
    pass


class DuplicateResourceException(DomainException):
    """Raised when attempting to create a resource that already exists."""
    pass


class PermissionDeniedException(DomainException):
    """Raised when a user lacks permission for an operation."""
    pass


class ValidationException(DomainException):
    """Raised when domain-level validation fails."""
    pass
