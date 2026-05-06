"""
URL routing for the Sharing app.
"""
from django.urls import path
from apps.sharing.api.views import (
    CreateFileShareAPIView,
    CreateFolderShareAPIView,
    ShareListAPIView,
    ShareRevokeAPIView,
    ShareAccessAPIView,
)

urlpatterns = [
    path('', ShareListAPIView.as_view(), name='share-list'),
    path('file/', CreateFileShareAPIView.as_view(), name='share-file'),
    path('folder/', CreateFolderShareAPIView.as_view(), name='share-folder'),
    path('<uuid:share_id>/', ShareRevokeAPIView.as_view(), name='share-revoke'),
    path('access/<str:token>/', ShareAccessAPIView.as_view(), name='share-access'),
]
