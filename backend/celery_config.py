import os
from urllib.parse import urlsplit, urlunsplit


def redis_database_url(base_url, database):
    parts = urlsplit(base_url)
    return urlunsplit((parts.scheme, parts.netloc, f"/{database}", parts.query, parts.fragment))

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
broker_url = os.getenv("CELERY_BROKER_URL", redis_database_url(redis_url, 0))
result_backend = os.getenv("CELERY_RESULT_BACKEND", redis_database_url(redis_url, 1))
timezone = "Asia/Kolkata"
enable_utc = True
broker_connection_retry_on_startup = True
