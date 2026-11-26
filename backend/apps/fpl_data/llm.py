import datetime
import logging

import httpx
from django.conf import settings
from groq import APIConnectionError, APIStatusError, Groq

logger = logging.getLogger(__name__)


def make_groq_client(timeout=None, max_retries=None) -> Groq:
    """Groq client with explicit limits.

    The SDK defaults (60 s timeout, 2 retries) let one stuck call hold a web thread or a
    Celery worker for minutes. The values come from GROQ_TIMEOUT_SECONDS and
    GROQ_MAX_RETRIES in settings; pass `timeout` / `max_retries` for calls that are only
    an optional polish and must fail fast (see GROQ_OPTIONAL_TIMEOUT_SECONDS).
    """
    return Groq(
        api_key=settings.GROQ_API_KEY,
        timeout=httpx.Timeout(settings.GROQ_TIMEOUT_SECONDS if timeout is None else timeout, connect=5.0),
        max_retries=settings.GROQ_MAX_RETRIES if max_retries is None else max_retries,
    )


# ---------------------------------------------------------------------------
# Global LLM budget and circuit breaker (shared by every web worker through Redis)
# ---------------------------------------------------------------------------
# Per-IP throttling alone cannot cap the bill: many IPs add up. Every LLM-backed web feature has a
# plain-text fallback, so when the budget is spent, or the LLM looks down, the callers simply skip it and
# the page still works (just with the template wording).
COOLDOWN_KEY = "llm:cooldown"


def _redis():
    # Imported here: services.py imports this module, so a top-level import would be circular.
    from .services import redis_client

    return redis_client


def llm_allowed() -> bool:
    """True when one more LLM call may be made right now. Counts the call against the budget.

    False when: the circuit breaker is open (a recent call timed out / was rate limited / hit a 5xx),
    the per-minute or per-day budget is used up, or Redis cannot be reached (no counter, no spending)."""
    try:
        redis = _redis()
        now = datetime.datetime.now(datetime.timezone.utc)
        minute_key = f"llm:budget:min:{now:%Y%m%d%H%M}"
        pipe = redis.pipeline(transaction=False)
        pipe.exists(COOLDOWN_KEY)
        pipe.incr(minute_key)
        pipe.expire(minute_key, 120)      # set on every call: a crash between INCR and EXPIRE can't leave a stuck key
        in_cooldown, used_minute, _ = pipe.execute()
        if in_cooldown or used_minute > settings.LLM_GLOBAL_PER_MINUTE:
            return False

        day_key = f"llm:budget:day:{now:%Y%m%d}"
        pipe = redis.pipeline(transaction=False)
        pipe.incr(day_key)
        pipe.expire(day_key, 2 * 86400)
        used_day, _ = pipe.execute()
        return used_day <= settings.LLM_GLOBAL_PER_DAY
    except Exception:
        logger.warning("LLM budget check failed; skipping the LLM call", exc_info=True)
        return False


def is_llm_outage(exc: BaseException) -> bool:
    """A failure that says the LLM service itself is struggling (not a bad answer or a bad request)."""
    if isinstance(exc, APIConnectionError):      # includes timeouts
        return True
    if isinstance(exc, APIStatusError):
        return exc.status_code in (408, 429) or exc.status_code >= 500
    return False


def llm_record_failure() -> None:
    """Open the circuit breaker for LLM_COOLDOWN_SECONDS, so a slow or rate-limited LLM costs one
    request a few seconds instead of making every visitor wait on it."""
    try:
        _redis().set(COOLDOWN_KEY, 1, ex=settings.LLM_COOLDOWN_SECONDS)
    except Exception:
        logger.warning("Could not record the LLM failure", exc_info=True)
