"""Environment-driven configuration. Same code runs in dev, staging and production;
only environment variables differ (12-factor)."""
import os


def _bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Config:
    APP_ENV = os.environ.get("APP_ENV", "development")      # development | staging | production
    APP_VERSION = os.environ.get("APP_VERSION", "dev")      # git SHA / tag, set by the pipeline
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
    LOG_FILE = os.environ.get("LOG_FILE", "")                # empty = stdout only
    SECURE_HEADERS = _bool("SECURE_HEADERS", True)
    HSTS = _bool("HSTS", False)                              # enable only behind HTTPS
    MAX_CONTENT_LENGTH = 64 * 1024                           # reject oversized request bodies
    SLOW_REQUEST_MS = int(os.environ.get("SLOW_REQUEST_MS", "500"))
    TRUST_PROXY = _bool("TRUST_PROXY", False)                # true when behind nginx/load balancer
    if os.environ.get("DATABASE"):
        DATABASE = os.environ["DATABASE"]
