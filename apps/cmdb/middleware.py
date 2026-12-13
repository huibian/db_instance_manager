import logging
import time
from typing import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse

logger = logging.getLogger("apps.cmdb.middleware")


class RequestTimingMiddleware:
    """统计每个 HTTP 请求总耗时"""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response
        self.slow_threshold_ms: float = getattr(settings, "SLOW_REQUEST_THRESHOLD_MS", 500.0)

    def __call__(self, request: HttpRequest) -> HttpResponse:
        start = time.perf_counter()
        status_code = 500

        try:
            response = self.get_response(request)
            status_code = response.status_code
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            response["X-request-Durations-Ms"] = f"{duration_ms:.2f}"
            return response

        finally:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            client_ip = self._get_client_ip(request)
            log_msg = (
                "method=%s path=%s status=%s duration_ms=%.2f client_ip=%s",
                request.method,
                request.get_full_path(),
                status_code,
                duration_ms,
                client_ip,
            )

            if duration_ms >= self.slow_threshold_ms:
                logger.warning("慢请求 " + log_msg[0], *log_msg[1:])
            else:
                logger.info(log_msg[0], *log_msg[1:])

    @staticmethod
    def _get_client_ip(request: HttpRequest) -> str:
        forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "-")
