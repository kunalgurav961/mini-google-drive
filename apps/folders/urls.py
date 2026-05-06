"""
URL routing for the Folders app.
"""
from django.urls import path
from apps.folders.api.views import (
    FolderListCreateAPIView,
    FolderDetailAPIView,
    FolderMoveAPIView,
    FolderStarAPIView,
)

urlpatterns = [
    path('', FolderListCreateAPIView.as_view(), name='folder-list-create'),
    path('<uuid:folder_id>/', FolderDetailAPIView.as_view(), name='folder-detail'),
    path('<uuid:folder_id>/move/', FolderMoveAPIView.as_view(), name='folder-move'),
    path('<uuid:folder_id>/star/', FolderStarAPIView.as_view(), name='folder-star'),
]
