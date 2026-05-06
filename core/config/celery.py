"""
Celery configuration for async task processing.
Only used in production with Redis. Safe to skip in local development.
"""
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.config.settings')

try:
    from celery import Celery

    app = Celery('minidrive')
    app.config_from_object('django.conf:settings', namespace='CELERY')
    app.autodiscover_tasks()

    @app.task(bind=True, ignore_result=True)
    def debug_task(self):
        """Debug task for testing Celery connectivity."""
        print(f'Request: {self.request!r}')

except ImportError:
    # Celery is optional — not needed for local dev with SQLite
    app = None
