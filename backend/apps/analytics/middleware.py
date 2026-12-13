import logging
import time

from django.conf import settings

from .recorder import FEATURE_PATHS, client_ip, record

logger = logging.getLogger(__name__)


class FeatureUsageMiddleware:
    """Counts POSTs to the public feature endpoints (see recorder.FEATURE_PATHS).

    Innermost middleware, so the measured time is the view's. Throttled (429) and failed requests are
    counted too. Counting must never break a request: any error here is logged and ignored.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        feature = None
        if request.method == "POST" and getattr(settings, "ANALYTICS_ENABLED", True):
            feature = FEATURE_PATHS.get(request.path)
        if feature is None:
            return self.get_response(request)

        started = time.monotonic()
        response = self.get_response(request)
        try:
            record(feature, response.status_code, (time.monotonic() - started) * 1000, client_ip(request))
        except Exception:
            logger.warning("Could not record feature usage", exc_info=True)
        return response
