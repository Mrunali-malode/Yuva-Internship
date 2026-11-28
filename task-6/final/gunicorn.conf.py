"""Gunicorn settings. Override with env vars (WEB_CONCURRENCY, PORT...)."""
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))   # SQLite + WAL: keep this small
threads = int(os.environ.get("GUNICORN_THREADS", "2"))
timeout = 30
graceful_timeout = 30
keepalive = 5
max_requests = 1000            # recycle workers to contain slow memory leaks
max_requests_jitter = 100
accesslog = None               # the app logs requests itself (with request id)
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info").lower()
forwarded_allow_ips = "*"      # behind nginx on a private docker network
