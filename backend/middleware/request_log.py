import logging
import time

logger = logging.getLogger("forge.request")
SLOW_MS = 1000


class RequestLogMiddleware:
    """One line per API request with its duration. Never logs the query string or body: they can hold personal data."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.perf_counter()
        response = self.get_response(request)
        ms = (time.perf_counter() - start) * 1000
        # The route pattern, not the address, so requests for different records group together.
        match = request.resolver_match
        level = logging.WARNING if response.status_code >= 500 or ms >= SLOW_MS else logging.INFO
        if match is None or "health" not in match.route:
            logger.log(level, "method=%s route=%s status=%s ms=%.0f", request.method, match.route if match else "-", response.status_code, ms)
        return response
