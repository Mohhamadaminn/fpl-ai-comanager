"""One place for the outgoing calls the web endpoints make to the official FPL API.

A plain `requests.get` opens a new TCP + TLS connection every time. Under load that is the slowest part of
a squad check, and it is wasted work: a pooled Session keeps the connection open and reuses it.
`requests.Session` is not guaranteed to be thread-safe, and gunicorn runs several threads per worker,
so each thread gets its own session."""
import threading

import requests
from requests.adapters import HTTPAdapter

# (connect, read) seconds: a stalled FPL API must not hold a web thread for long.
FPL_WEB_TIMEOUT = (3.05, 8)

_local = threading.local()


def fpl_session() -> requests.Session:
    session = getattr(_local, "session", None)
    if session is None:
        session = requests.Session()
        adapter = HTTPAdapter(pool_connections=2, pool_maxsize=4)
        session.mount("https://", adapter)
        session.headers.update({"User-Agent": "Mozilla/5.0 (compatible; PuckFPL/1.0)"})
        _local.session = session
    return session
