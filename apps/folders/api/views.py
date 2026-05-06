"""
API views for folder operations.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from apps.folders.api.serializers import (
    FolderSerializer,
    FolderCreateSerializer,
    FolderRenameSerializer,
    FolderMoveSerializer,
)
from apps.storage.api.serializers import FileSerializer
from apps.folders.services.folder_service import FolderService
from core.exceptions import ResourceNotFoundException, DuplicateResourceException


class FolderListCreateAPIView(APIView):
    """
    GET  /api/v1/folders/ — List folders (and files) at root or inside a parent.
    POST /api/v1/folders/ — Create a new folder.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        parent_id = request.query_params.get('parent')
        service = FolderService()
        contents = service.get_directory_contents(str(request.user.id), parent_id)
        return Response({
            'folders': FolderSerializer(contents['folders'], many=True).data,
            'files': FileSerializer(contents['files'], many=True).data,
        })

    def post(self, request):
        serializer = FolderCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = FolderService()
        try:
            folder = service.create_folder(
                user=request.user,
                name=serializer.validated_data['name'],
                parent_id=str(serializer.validated_data['parent']) if serializer.validated_data.get('parent') else None,
            )
            return Response(
                FolderSerializer(folder).data,
                status=status.HTTP_201_CREATED,
            )
        except DuplicateResourceException as e:
            return Response({'error': str(e)}, status=status.HTTP_409_CONFLICT)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class FolderDetailAPIView(APIView):
    """
    GET    /api/v1/folders/<id>/ — Get folder details with breadcrumb.
    PATCH  /api/v1/folders/<id>/ — Rename a folder.
    DELETE /api/v1/folders/<id>/ — Delete a folder.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, folder_id):
        service = FolderService()
        try:
            folder = service.get_folder(str(folder_id), str(request.user.id))
            return Response(FolderSerializer(folder).data)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)

    def patch(self, request, folder_id):
        serializer = FolderRenameSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = FolderService()
        try:
            folder = service.rename_folder(
                str(folder_id), str(request.user.id),
                serializer.validated_data['name'],
            )
            return Response(FolderSerializer(folder).data)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)

    def delete(self, request, folder_id):
        service = FolderService()
        try:
            service.delete_folder(str(folder_id), str(request.user.id))
            return Response(
                {'message': 'Folder deleted successfully.'},
                status=status.HTTP_200_OK,
            )
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class FolderMoveAPIView(APIView):
    """
    POST /api/v1/folders/<id>/move/ — Move a folder to a new parent.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, folder_id):
        serializer = FolderMoveSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = FolderService()
        try:
            folder = service.move_folder(
                str(folder_id), str(request.user.id),
                str(serializer.validated_data['parent']) if serializer.validated_data.get('parent') else None,
            )
            return Response(FolderSerializer(folder).data)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class FolderStarAPIView(APIView):
    """
    POST /api/v1/folders/<id>/star/ — Toggle star on a folder.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, folder_id):
        service = FolderService()
        try:
            folder = service.toggle_star(str(folder_id), str(request.user.id))
            return Response({
                'message': f'Folder {"starred" if folder.is_starred else "unstarred"}.',
                'is_starred': folder.is_starred,
            })
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
