"""
Request logging middleware for audit and debugging.
"""
import logging
import time

logger = logging.getLogger('apps')


class RequestLoggingMiddleware:
    """
    Middleware that logs each request with timing information.
    Useful for debugging and performance monitoring.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()

        response = self.get_response(request)

        duration = time.time() - start_time
        logger.info(
            f"{request.method} {request.path} "
            f"-> {response.status_code} "
            f"({duration:.3f}s) "
            f"[{request.META.get('REMOTE_ADDR', 'unknown')}]"
        )

        return response
