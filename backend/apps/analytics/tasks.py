from celery import shared_task

from .recorder import flush_to_db


@shared_task
def flush_usage_stats_task():
    return flush_to_db()
