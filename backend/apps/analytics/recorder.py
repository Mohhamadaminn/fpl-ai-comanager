"""Cheap usage counting for the public endpoints.

Every counted request does ONE Redis pipeline (a few HINCRBY + one PFADD): no database write on the
request path. `flush_to_db` (run hourly by Celery beat) copies the day's totals into
`FeatureUsageDaily`. Redis keeps the counters for a few days, so a missed flush loses nothing.

Privacy: the raw IP address is never stored. A visitor is HMAC(SECRET_KEY, "<UTC day>|<ip>"), which is
only fed into a HyperLogLog (a counter, it cannot list its members). The day is part of the hash, so
the same person cannot be recognised from one day to the next.
"""
import datetime
import hashlib
import hmac
import logging

from django.conf import settings

logger = logging.getLogger(__name__)

# POST path -> feature name. "visit" is the once-per-session beacon sent by the frontend.
FEATURE_PATHS = {
    "/api/visit/": "visit",
    "/api/follow-click/": "instagram_click",
    "/api/compare-players/": "compare",
    "/api/squad-insights/": "squad_check",
    "/api/squad-xp/": "squad_xp",
}
FEATURES = tuple(FEATURE_PATHS.values())
FEATURE_LABELS = {
    "visit": "Site visits",
    "instagram_click": "Instagram banner clicks",
    "compare": "Compare players",
    "squad_check": "Squad Check",
    "squad_xp": "Squad xP",
}

KEY_TTL_SECONDS = 3 * 86400
COUNTER_FIELDS = ("calls", "ok", "errors", "throttled", "dur_ms")


def _redis():
    # Imported here: services.py builds the shared Redis client from settings at import time.
    from apps.fpl_data.services import redis_client

    return redis_client


def _utc_today():
    return datetime.datetime.now(datetime.timezone.utc).date()


def counter_key(day, feature):
    return f"an:{day:%Y%m%d}:{feature}"


def visitors_key(day, feature):
    return f"an:uv:{day:%Y%m%d}:{feature}"


def client_ip(request):
    """Same rule as DRF's throttles: trust only the last NUM_PROXIES hops of X-Forwarded-For."""
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    num_proxies = settings.REST_FRAMEWORK.get("NUM_PROXIES")
    if xff and num_proxies:
        addrs = xff.split(",")
        return addrs[-min(num_proxies, len(addrs))].strip()
    return request.META.get("REMOTE_ADDR", "")


def visitor_hash(ip, day):
    key = str(settings.SECRET_KEY or "").encode()
    return hmac.new(key, f"{day:%Y%m%d}|{ip}".encode(), hashlib.sha256).hexdigest()[:32]


def record(feature, status_code, duration_ms, ip):
    day = _utc_today()
    key = counter_key(day, feature)
    uv_key = visitors_key(day, feature)
    pipe = _redis().pipeline(transaction=False)
    pipe.hincrby(key, "calls", 1)
    if status_code == 429:
        pipe.hincrby(key, "throttled", 1)
    elif status_code >= 400:
        pipe.hincrby(key, "errors", 1)
    else:
        pipe.hincrby(key, "ok", 1)
        pipe.hincrby(key, "dur_ms", int(duration_ms))
    pipe.pfadd(uv_key, visitor_hash(ip, day))
    pipe.expire(key, KEY_TTL_SECONDS)
    pipe.expire(uv_key, KEY_TTL_SECONDS)
    pipe.execute()


def _text(value):
    return value.decode() if isinstance(value, bytes) else value


def flush_to_db(today=None):
    """Copy today's and yesterday's Redis totals into the database. Safe to run any number of times:
    the Redis values are the day's absolute totals, so each run simply overwrites the row."""
    from .models import FeatureUsageDaily

    r = _redis()
    today = today or _utc_today()
    flushed = 0
    for day in (today, today - datetime.timedelta(days=1)):
        for feature in FEATURES:
            raw = r.hgetall(counter_key(day, feature))
            if not raw:
                continue
            values = {_text(k): int(v) for k, v in raw.items()}
            calls = values.get("calls", 0)
            existing = FeatureUsageDaily.objects.filter(date=day, feature=feature).first()
            if existing and existing.calls > calls:
                # Redis lost data (restart without persistence): never lower what is already saved.
                continue
            FeatureUsageDaily.objects.update_or_create(
                date=day,
                feature=feature,
                defaults={
                    "calls": calls,
                    "ok": values.get("ok", 0),
                    "errors": values.get("errors", 0),
                    "throttled": values.get("throttled", 0),
                    "total_duration_ms": values.get("dur_ms", 0),
                    "unique_visitors": r.pfcount(visitors_key(day, feature)),
                },
            )
            flushed += 1
    return flushed
