"""
URL routing for the Activity app.
"""
from django.urls import path
from apps.activity.api.views import ActivityListAPIView

urlpatterns = [
    path('', ActivityListAPIView.as_view(), name='activity-list'),
]
