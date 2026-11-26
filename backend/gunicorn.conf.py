"""Gunicorn settings for production (used by the Dockerfile and docker-compose.prod.yml).

Threaded workers: a request that is waiting on Groq or the FPL API only occupies one
thread, so a few slow requests no longer freeze the whole API (3 sync workers could be
fully blocked by 3 slow requests).

Note: with the gthread worker the `timeout` setting only detects a hung worker process,
it does not cut off one slow request. How long a single request can take is therefore
bounded by the explicit timeouts on the outgoing calls (GROQ_TIMEOUT_SECONDS,
requests timeouts), not by this value.

Sizing (about 50 people using Squad Check at the same moment): the heavy work is cached (shared model
inputs per worker, per-squad results in Redis), so most requests are short and wait on I/O. Threads
are therefore the knob that matters: WEB_CONCURRENCY x GUNICORN_THREADS requests run at once
(3 x 8 = 24 by default); the rest queue in `backlog` for a moment instead of being refused. Each
thread keeps one database connection (see DB_CONN_MAX_AGE below), so keep that product well under
PostgreSQL's max_connections (100 by default).
"""
import os

# Keep each thread's database connection open between requests (a new connection per request costs a
# handshake and a new PostgreSQL process). Set only for the web process: settings.py defaults to 0.
os.environ.setdefault("DB_CONN_MAX_AGE", "60")

bind = "0.0.0.0:8000"
workers = int(os.environ.get("WEB_CONCURRENCY", "3"))
worker_class = "gthread"
threads = int(os.environ.get("GUNICORN_THREADS", "8"))
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "90"))
graceful_timeout = 30
keepalive = 5
backlog = 512
# Recycle workers now and then (with a random spread so they never all restart together) to cap slow
# memory growth from the in-process caches.
max_requests = 2000
max_requests_jitter = 200
# Heartbeat files in memory: on Docker's overlay filesystem a slow disk can make a healthy worker look hung.
worker_tmp_dir = "/dev/shm"
