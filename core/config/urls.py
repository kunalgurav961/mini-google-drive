"""
Root URL configuration for Mini Google Drive.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

schema_view = get_schema_view(
    openapi.Info(
        title="Mini Google Drive API",
        default_version='v1',
        description="Production-grade REST API for cloud file storage and sharing.",
        contact=openapi.Contact(email="admin@minidrive.dev"),
        license=openapi.License(name="MIT"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    # Frontend SPA
    path('', TemplateView.as_view(template_name='index.html'), name='home'),

    # Admin
    path('admin/', admin.site.urls),

    # API Documentation (Swagger)
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),

    # API v1 endpoints
    path('api/v1/auth/', include('apps.users.urls')),
    path('api/v1/storage/', include('apps.storage.urls')),
    path('api/v1/folders/', include('apps.folders.urls')),
    path('api/v1/sharing/', include('apps.sharing.urls')),
    path('api/v1/activity/', include('apps.activity.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
