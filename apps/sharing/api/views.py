"""
API views for sharing operations.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny

from apps.sharing.api.serializers import (
    ShareLinkSerializer,
    CreateFileShareSerializer,
    CreateFolderShareSerializer,
)
from apps.sharing.services.share_service import SharingService
from apps.storage.api.serializers import FileSerializer
from apps.folders.api.serializers import FolderSerializer
from core.exceptions import ResourceNotFoundException, PermissionDeniedException


class CreateFileShareAPIView(APIView):
    """
    POST /api/v1/sharing/file/ — Create a share link for a file.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CreateFileShareSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = SharingService()
        try:
            share = service.create_file_share(
                user=request.user,
                file_id=str(serializer.validated_data['file_id']),
                permission=serializer.validated_data['permission'],
                expires_hours=serializer.validated_data.get('expires_hours'),
            )
            return Response(
                ShareLinkSerializer(share).data,
                status=status.HTTP_201_CREATED,
            )
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class CreateFolderShareAPIView(APIView):
    """
    POST /api/v1/sharing/folder/ — Create a share link for a folder.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CreateFolderShareSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = SharingService()
        try:
            share = service.create_folder_share(
                user=request.user,
                folder_id=str(serializer.validated_data['folder_id']),
                permission=serializer.validated_data['permission'],
                expires_hours=serializer.validated_data.get('expires_hours'),
            )
            return Response(
                ShareLinkSerializer(share).data,
                status=status.HTTP_201_CREATED,
            )
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class ShareListAPIView(APIView):
    """
    GET /api/v1/sharing/ — List all active share links created by the user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        service = SharingService()
        shares = service.get_user_shares(str(request.user.id))
        return Response(ShareLinkSerializer(shares, many=True).data)


class ShareRevokeAPIView(APIView):
    """
    DELETE /api/v1/sharing/<id>/ — Revoke a share link.
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, share_id):
        service = SharingService()
        try:
            service.revoke_share(str(share_id), str(request.user.id))
            return Response({'message': 'Share link revoked.'}, status=status.HTTP_200_OK)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class ShareAccessAPIView(APIView):
    """
    GET /api/v1/sharing/access/<token>/ — Access a shared resource (public, no auth).
    """
    permission_classes = [AllowAny]

    def get(self, request, token):
        service = SharingService()
        try:
            link = service.access_share(token)
            response_data = {
                'share': ShareLinkSerializer(link).data,
            }
            # Include the actual resource data
            if link.file:
                response_data['file'] = FileSerializer(link.file).data
            if link.folder:
                response_data['folder'] = FolderSerializer(link.folder).data

            return Response(response_data)
        except (ResourceNotFoundException, PermissionDeniedException) as e:
            error_status = (
                status.HTTP_404_NOT_FOUND
                if isinstance(e, ResourceNotFoundException)
                else status.HTTP_403_FORBIDDEN
            )
            return Response({'error': str(e)}, status=error_status)
