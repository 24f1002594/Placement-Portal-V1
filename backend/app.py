from flask import Flask, jsonify, request
from application.config import LocalDevelopmentConfig, DeploymentConfig
from application.database import db
from application.security import jwt, limiter
from seed import seed_database
from flask_cors import CORS
from application.celery_init import celery_init_app
from celery.schedules import crontab
from application.tasks import *
from application.cache import cache
from datetime import datetime
from sqlalchemy import text
import os
from werkzeug.exceptions import RequestEntityTooLarge
from urllib.parse import urlsplit, urlunsplit


def redis_database_url(base_url, database):
    """Return a Redis URL with one selected database path."""
    parts = urlsplit(base_url)
    return urlunsplit((parts.scheme, parts.netloc, f"/{database}", parts.query, parts.fragment))

def create_app(push_context=False):
    app = Flask(__name__)
    config = DeploymentConfig if os.getenv("APP_ENV") == "production" else LocalDevelopmentConfig
    if config is DeploymentConfig:
        required = (
            "JWT_SECRET_KEY", "ADMIN_PASSWORD", "DATABASE_URL", "REDIS_URL",
            "FRONTEND_ORIGIN", "EXPORT_FOLDER", "RESUME_FOLDER", "SMTP_HOST", "MAIL_FROM",
        )
        missing = [name for name in required if not os.getenv(name)]
        if missing:
            raise RuntimeError(f"Production startup requires: {', '.join(missing)}")
    app.config.from_object(config)
    if config is DeploymentConfig:
        # Resolve deployment values when the app factory runs. This supports
        # runtime-provided secrets and avoids freezing env values at import.
        app.config.update(
            SQLALCHEMY_DATABASE_URI=os.environ["DATABASE_URL"],
            JWT_SECRET_KEY=os.environ["JWT_SECRET_KEY"],
            EXPORT_FOLDER=os.environ["EXPORT_FOLDER"],
            RESUME_FOLDER=os.environ["RESUME_FOLDER"],
        )
    # Resume endpoints are the only file-upload workflows in this V1 app.
    # Leave room for multipart headers while bounding request-body buffering.
    app.config["MAX_CONTENT_LENGTH"] = 7 * 1024 * 1024
    db.init_app(app)
    jwt.init_app(app)
    app.config["RATELIMIT_STORAGE_URI"] = os.getenv(
        "RATELIMIT_STORAGE_URI",
        redis_database_url(os.getenv("REDIS_URL", "redis://localhost:6379"), 1) if config is DeploymentConfig else "memory://",
    )
    app.config["RATELIMIT_HEADERS_ENABLED"] = True
    limiter.init_app(app)
    if config is DeploymentConfig:
        allowed_origins = [origin.strip() for origin in os.getenv("FRONTEND_ORIGINS", os.getenv("FRONTEND_ORIGIN", "")).split(",") if origin.strip()]
    else:
        allowed_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
        configured_origin = os.getenv("FRONTEND_ORIGIN")
        if configured_origin:
            allowed_origins.append(configured_origin)
    CORS(app, resources={r"/*": {"origins": allowed_origins}})

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        # API responses can contain account or placement information. Keep them
        # out of browser and intermediary caches; the service worker also skips
        # API requests entirely.
        if request.path not in ("/", "/index.html") and not request.path.startswith("/static/"):
            response.headers["Cache-Control"] = "private, no-store"
        return response

    @app.errorhandler(RequestEntityTooLarge)
    def upload_too_large(_error):
        return jsonify(message="Uploads must be 6 MB or smaller."), 413

    if push_context:
        app.app_context().push()
    return app


app = create_app(push_context=True)

with app.app_context():
    db.create_all()
    # SQLite create_all does not add columns to existing databases. Keep this
    # small, additive migration so existing local data remains intact.
    migrations = {
        "user": {
            "password_changed_at": "DATETIME",
            "session_version": "INTEGER NOT NULL DEFAULT 0",
        },
        "student": {
            "branch": "TEXT",
            "graduation_year": "INTEGER",
            "resume_filename": "TEXT",
        },
        "drive": {
            "eligible_branches": "TEXT DEFAULT 'All'",
            "eligible_years": "TEXT DEFAULT 'All'",
            "drive_date": "DATETIME",
        },
    }
    for table, columns in migrations.items():
        existing = {row[1] for row in db.session.execute(text(f"PRAGMA table_info({table})"))}
        for column, definition in columns.items():
            if column not in existing:
                db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {definition}"))
    db.session.commit()
    seed_database()

app.config["CACHE_TYPE"] = "RedisCache"
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
app.config["CACHE_REDIS_URL"] = os.getenv("CACHE_REDIS_URL", redis_database_url(redis_url, 0))
app.config["CACHE_DEFAULT_TIMEOUT"] = 300

cache.init_app(app)

celery = celery_init_app(app)
celery.autodiscover_tasks()

#backend jobs
@celery.on_after_finalize.connect
def setup_periodic_tasks(sender, **kwargs):
    sender.add_periodic_task(
        crontab(hour=9, minute=0),
        deadline.s()
    )
    sender.add_periodic_task(
        crontab(hour=8, minute=0, day_of_month=1),
        admin_report.s()
    )

import application.routes as routes  # noqa: F401; route decorators register on the active app


if __name__ == "__main__":
    app.run()

