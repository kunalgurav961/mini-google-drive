"""
API views for file operations.
"""
from django.http import FileResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from apps.storage.api.serializers import (
    FileSerializer,
    FileUploadSerializer,
    FileRenameSerializer,
    FileMoveSerializer,
    TrashFileSerializer,
)
from apps.storage.services.upload_service import FileUploadService, FileService
from core.exceptions import ResourceNotFoundException, QuotaExceededException


class FileUploadAPIView(APIView):
    """
    POST /api/v1/storage/upload/ — Upload a file.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = FileUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        file_obj = serializer.validated_data['file']
        folder_id = serializer.validated_data.get('folder')

        upload_service = FileUploadService()
        try:
            file_record = upload_service.upload_file(
                user=request.user,
                file_stream=file_obj,
                filename=file_obj.name,
                mime_type=file_obj.content_type or 'application/octet-stream',
                size=file_obj.size,
                folder_id=folder_id,
            )
            return Response(
                FileSerializer(file_record).data,
                status=status.HTTP_201_CREATED,
            )
        except QuotaExceededException as e:
            return Response({'error': str(e)}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class FileListAPIView(APIView):
    """
    GET /api/v1/storage/files/ — List files for the current user.
    Query params: folder=<uuid>, search=<query>
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        service = FileService()
        search_query = request.query_params.get('search')
        folder_id = request.query_params.get('folder')

        if search_query:
            files = service.search_files(str(request.user.id), search_query)
        else:
            files = service.get_user_files(str(request.user.id), folder_id)

        return Response(FileSerializer(files, many=True).data)


class FileDetailAPIView(APIView):
    """
    GET    /api/v1/storage/files/<id>/ — Get file details.
    PATCH  /api/v1/storage/files/<id>/ — Rename a file.
    DELETE /api/v1/storage/files/<id>/ — Soft-delete (trash) a file.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        service = FileService()
        try:
            file = service.get_file(str(file_id), str(request.user.id))
            return Response(FileSerializer(file).data)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)

    def patch(self, request, file_id):
        serializer = FileRenameSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = FileService()
        try:
            file = service.rename_file(
                str(file_id), str(request.user.id),
                serializer.validated_data['name'],
            )
            return Response(FileSerializer(file).data)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)

    def delete(self, request, file_id):
        service = FileService()
        try:
            service.delete_file(str(file_id), str(request.user.id))
            return Response({'message': 'File moved to trash.'}, status=status.HTTP_200_OK)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class FileDownloadAPIView(APIView):
    """
    GET /api/v1/storage/files/<id>/download/ — Download a file.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        service = FileService()
        try:
            file_record, file_stream = service.download_file(
                str(file_id), str(request.user.id),
            )
            response = FileResponse(
                file_stream,
                content_type=file_record.mime_type,
            )
            response['Content-Disposition'] = (
                f'attachment; filename="{file_record.original_name}"'
            )
            return response
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class FileMoveAPIView(APIView):
    """
    POST /api/v1/storage/files/<id>/move/ — Move a file to a folder.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, file_id):
        serializer = FileMoveSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = FileService()
        try:
            file = service.move_file(
                str(file_id), str(request.user.id),
                str(serializer.validated_data['folder']) if serializer.validated_data['folder'] else None,
            )
            return Response(FileSerializer(file).data)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class FileStarAPIView(APIView):
    """
    POST /api/v1/storage/files/<id>/star/ — Toggle star on a file.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, file_id):
        service = FileService()
        try:
            file = service.toggle_star(str(file_id), str(request.user.id))
            return Response({
                'message': f'File {"starred" if file.is_starred else "unstarred"}.',
                'is_starred': file.is_starred,
            })
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class TrashListAPIView(APIView):
    """
    GET /api/v1/storage/trash/ — List all files in the user's trash.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        service = FileService()
        files = service.get_trash(str(request.user.id))
        return Response(TrashFileSerializer(files, many=True).data)


class TrashRestoreAPIView(APIView):
    """
    POST /api/v1/storage/trash/<id>/restore/ — Restore a file from trash.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, file_id):
        service = FileService()
        try:
            file = service.restore_file(str(file_id), str(request.user.id))
            return Response(FileSerializer(file).data)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class TrashDeleteAPIView(APIView):
    """
    DELETE /api/v1/storage/trash/<id>/ — Permanently delete a file from trash.
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, file_id):
        service = FileService()
        try:
            service.permanent_delete(str(file_id), str(request.user.id))
            return Response({'message': 'File permanently deleted.'}, status=status.HTTP_200_OK)
        except ResourceNotFoundException as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


class StarredListAPIView(APIView):
    """
    GET /api/v1/storage/starred/ — List all starred files.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        service = FileService()
        files = service.get_starred(str(request.user.id))
        return Response(FileSerializer(files, many=True).data)
