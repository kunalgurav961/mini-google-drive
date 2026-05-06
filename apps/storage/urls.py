"""
URL routing for the Storage app.
"""
from django.urls import path
from apps.storage.api.views import (
    FileUploadAPIView,
    FileListAPIView,
    FileDetailAPIView,
    FileDownloadAPIView,
    FileMoveAPIView,
    FileStarAPIView,
    TrashListAPIView,
    TrashRestoreAPIView,
    TrashDeleteAPIView,
    StarredListAPIView,
)

urlpatterns = [
    # File operations
    path('upload/', FileUploadAPIView.as_view(), name='file-upload'),
    path('files/', FileListAPIView.as_view(), name='file-list'),
    path('files/<uuid:file_id>/', FileDetailAPIView.as_view(), name='file-detail'),
    path('files/<uuid:file_id>/download/', FileDownloadAPIView.as_view(), name='file-download'),
    path('files/<uuid:file_id>/move/', FileMoveAPIView.as_view(), name='file-move'),
    path('files/<uuid:file_id>/star/', FileStarAPIView.as_view(), name='file-star'),

    # Trash operations
    path('trash/', TrashListAPIView.as_view(), name='trash-list'),
    path('trash/<uuid:file_id>/restore/', TrashRestoreAPIView.as_view(), name='trash-restore'),
    path('trash/<uuid:file_id>/', TrashDeleteAPIView.as_view(), name='trash-delete'),

    # Starred files
    path('starred/', StarredListAPIView.as_view(), name='starred-list'),
]
