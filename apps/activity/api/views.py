"""
API views for activity log queries.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.activity.api.serializers import ActivityLogSerializer
from apps.activity.services.activity_service import ActivityLogger


class ActivityListAPIView(APIView):
    """
    GET /api/v1/activity/ — List recent activity for the authenticated user.
    Query params: limit=<int>
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = int(request.query_params.get('limit', 50))
        limit = min(limit, 200)  # Cap at 200
        activities = ActivityLogger.get_user_activity(str(request.user.id), limit=limit)
        return Response(ActivityLogSerializer(activities, many=True).data)
