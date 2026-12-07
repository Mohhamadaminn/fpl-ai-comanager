from celery import shared_task
import asyncio
import requests
from telegram import Bot
import logging
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from .services import sync_bootstrap_data, sync_live_gameweek_stats, sync_fixtures, format_squad_performance_message
from .models import Gameweek, PlayerGameweekStat


# The FPL API regularly errors or times out (especially while it updates after a gameweek).
# Retry network failures with exponential backoff instead of waiting for the next schedule slot.
FPL_SYNC_RETRY = {
    "autoretry_for": (requests.RequestException,),
    "retry_backoff": 30,
    "retry_backoff_max": 600,
    "retry_jitter": True,
    "max_retries": 3,
}


@shared_task(**FPL_SYNC_RETRY)
def sync_bootstrap_task():
    sync_bootstrap_data()
    for gameweek in Gameweek.objects.filter(finished=True):
        if PlayerGameweekStat.objects.filter(gameweek=gameweek, is_final=False).exists():
            sync_live_gameweek_stats(gameweek.fpl_id)


# Remembers that the official (FPL-confirmed) data of a gameweek was fetched once, so the 5-minute
# task stops calling FPL for it. Losing the key only costs one extra fetch.
OFFICIAL_SYNCED_KEY = "fpl:gw:{}:official_synced"
OFFICIAL_SYNCED_TTL = 14 * 24 * 3600


def _official_already_synced(marker):
    """The marker only saves a repeated fetch, so a cache outage must never break the sync:
    if it cannot be read, assume "not synced" (worst case: one extra fetch)."""
    try:
        return bool(cache.get(marker))
    except Exception:
        logger.warning("Could not read the official-sync marker", exc_info=True)
        return False


def finalize_finished_gameweeks():
    """Make the points of the current gameweek usable as soon as every match is over.

    FPL only sets `finished` on fixtures (and the gameweek) once the whole gameweek is checked, often
    a day after the last match. In between, fixtures are `finished_provisional` and the live
    endpoint already has the points with bonus. So:

    - every fixture finished or provisional -> the stats are stored as final (is_final=True) and
      refreshed on every run, so late corrections still arrive while FPL finalizes the gameweek;
    - once FPL itself marks every fixture finished -> one last fetch, then the gameweek flags are
      flipped and the 5-minute task stops calling FPL for it.

    Returns True when the gameweek was handled here (the plain live sync must be skipped).
    """
    current = Gameweek.objects.filter(is_current=True).first()
    if not current:
        return False

    fixtures = current.fixtures.all()
    if not fixtures.exists() or fixtures.filter(finished=False, finished_provisional=False).exists():
        return False  # matches are still to be played

    official = current.finished or not fixtures.filter(finished=False).exists()
    marker = OFFICIAL_SYNCED_KEY.format(current.fpl_id)
    if official and _official_already_synced(marker):
        return True

    # Fetch BEFORE flipping any flag: if the request fails nothing has changed, so the next run
    # (or the Celery retry) just tries again instead of leaving stale stats marked as final.
    sync_live_gameweek_stats(current.fpl_id, final=True)

    if official:
        next_gameweek = (
            Gameweek.objects.filter(fpl_id__gt=current.fpl_id)
            .order_by("fpl_id")
            .first()
        )
        with transaction.atomic():
            current.finished = True
            current.is_current = False
            current.save(update_fields=["finished", "is_current"])
            PlayerGameweekStat.objects.filter(gameweek=current).update(is_final=True)
            if next_gameweek:
                Gameweek.objects.filter(is_next=True).exclude(pk=next_gameweek.pk).update(is_next=False)
                next_gameweek.is_next = True
                next_gameweek.save(update_fields=["is_next"])
        try:
            cache.set(marker, 1, OFFICIAL_SYNCED_TTL)
        except Exception:
            logger.warning("Could not store the official-sync marker", exc_info=True)

    return True


@shared_task(**FPL_SYNC_RETRY)
def sync_live_stats_task():
    current_gw = Gameweek.objects.filter(is_current=True).first()
    if not current_gw:
        return

    # Fixture completion is the finalization signal, so it must be fresh. The 6-hourly fixtures
    # task is far too slow for that: refresh only the current gameweek's fixtures (one small
    # request) until FPL has officially finished all of them.
    if not current_gw.finished or current_gw.fixtures.filter(finished=False).exists():
        sync_fixtures(current_gw.fpl_id)

    if not finalize_finished_gameweeks():
        sync_live_gameweek_stats(current_gw.fpl_id)


@shared_task(**FPL_SYNC_RETRY)
def sync_fixtures_task():
    sync_fixtures()



logger = logging.getLogger(__name__)


@shared_task(rate_limit="10/m", bind=True, max_retries=2, default_retry_delay=30)
def generate_performance_task(self, fpl_team_id, gameweek_id, telegram_chat_id, lang="en"):
    from apps.notifications.translations import t
    try:
        gameweek = Gameweek.objects.get(id=gameweek_id)
        message = format_squad_performance_message(fpl_team_id, gameweek, lang)

        bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
        asyncio.run(bot.send_message(chat_id=telegram_chat_id, text=message, parse_mode="Markdown"))

    except Exception as exc:
        logger.exception(f"generate_performance_task failed for team {fpl_team_id}, gameweek {gameweek_id}")
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc)
        try:
            bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
            asyncio.run(bot.send_message(chat_id=telegram_chat_id, text=t("performance_failed", lang)))
        except Exception:
            logger.exception("Also failed to send failure notification to user")