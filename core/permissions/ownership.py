"""
Custom permissions for the Mini Google Drive API.
"""
from rest_framework.permissions import BasePermission


class IsFileOwner(BasePermission):
    """
    Permission that checks if the request user is the owner of a file.
    """

    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user


class IsFolderOwner(BasePermission):
    """
    Permission that checks if the request user is the owner of a folder.
    """

    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user


class IsShareLinkOwner(BasePermission):
    """
    Permission that checks if the request user created the share link.
    """

    def has_object_permission(self, request, view, obj):
        return obj.created_by == request.user
