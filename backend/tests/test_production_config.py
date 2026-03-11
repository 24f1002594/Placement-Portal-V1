"""Fail-closed production settings and SMTP transport checks."""

import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

# app.py initializes its development singleton at import time. Keep that import
# isolated from the user's local SQLite file, as the workflow tests do.
from application.config import LocalDevelopmentConfig
from celery_config import redis_database_url

LocalDevelopmentConfig.SQLALCHEMY_DATABASE_URI = "sqlite://"
from app import create_app, setup_periodic_tasks  # noqa: E402
from application import tasks  # noqa: E402


REQUIRED_PRODUCTION_ENV = (
    "JWT_SECRET_KEY", "ADMIN_PASSWORD", "DATABASE_URL", "REDIS_URL",
    "FRONTEND_ORIGIN", "EXPORT_FOLDER", "RESUME_FOLDER", "SMTP_HOST", "MAIL_FROM",
)


def test_production_startup_rejects_missing_required_settings(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    for key in REQUIRED_PRODUCTION_ENV:
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(RuntimeError, match="Production startup requires") as error:
        create_app()

    assert all(key in str(error.value) for key in REQUIRED_PRODUCTION_ENV)


def test_production_startup_uses_explicit_database_and_cors(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_ENV", "production")
    for key in REQUIRED_PRODUCTION_ENV:
        monkeypatch.setenv(key, f"value-for-{key}")
    monkeypatch.setenv("DATABASE_URL", "sqlite:////tmp/placement-production-config-test.sqlite3")
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:16382")
    monkeypatch.setenv("FRONTEND_ORIGIN", "https://portal.example.test")
    monkeypatch.setenv("FRONTEND_ORIGINS", "https://portal.example.test,https://admin.example.test")
    monkeypatch.setenv("EXPORT_FOLDER", str(tmp_path / "exports"))
    monkeypatch.setenv("RESUME_FOLDER", str(tmp_path / "resumes"))

    app = create_app()

    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:////tmp/placement-production-config-test.sqlite3"
    assert app.config["EXPORT_FOLDER"] == str(tmp_path / "exports")
    assert app.config["RESUME_FOLDER"] == str(tmp_path / "resumes")
    response = app.test_client().get("/", headers={"Origin": "https://admin.example.test"})
    assert response.headers["Access-Control-Allow-Origin"] == "https://admin.example.test"


def test_production_email_uses_tls_and_configured_auth(monkeypatch):
    events = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            events.append(("connect", host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def starttls(self, context):
            events.append(("tls", context))

        def login(self, username, password):
            events.append(("login", username, password))

        def send_message(self, message):
            events.append(("send", message["To"], message["Subject"]))

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USERNAME", "mailer")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.setenv("MAIL_FROM", "portal@example.test")
    monkeypatch.delenv("SMTP_USE_TLS", raising=False)
    monkeypatch.setattr(tasks.smtplib, "SMTP", FakeSMTP)

    tasks.send_email("student@example.test", "Test message", "Hello")

    assert events[0] == ("connect", "smtp.example.test", 587, 10)
    assert events[1][0] == "tls"
    assert events[2] == ("login", "mailer", "secret")
    assert events[3] == ("send", "student@example.test", "Test message")


@pytest.mark.parametrize(("base", "expected"), [
    ("redis://cache.example.test:6379", "redis://cache.example.test:6379/1"),
    ("rediss://user:pass@cache.example.test:6380/7?ssl_cert_reqs=required", "rediss://user:pass@cache.example.test:6380/1?ssl_cert_reqs=required"),
])
def test_redis_database_url_replaces_any_existing_database_path(base, expected):
    assert redis_database_url(base, 1) == expected


def test_application_email_retries_transient_smtp_failures(monkeypatch):
    attempts = []

    def intermittent_send(*args, **kwargs):
        attempts.append(args)
        if len(attempts) < 3:
            raise OSError("temporary SMTP connection failure")
        return "sent"

    monkeypatch.setattr(tasks, "send_email", intermittent_send)
    result = tasks.application_update.apply(args=("student@example.test", "Backend Engineer", "shortlisted"))

    assert result.get() == "sent"
    assert len(attempts) == 3
    assert tasks.application_update.max_retries == 3
    assert tasks.application_update.retry_backoff is True


def test_periodic_tasks_register_expected_local_schedule():
    class ScheduleCollector:
        def __init__(self):
            self.entries = []

        def add_periodic_task(self, schedule, signature):
            self.entries.append((schedule, signature))

    sender = ScheduleCollector()
    setup_periodic_tasks(sender)

    assert len(sender.entries) == 2
    schedules = {signature.task: schedule for schedule, signature in sender.entries}
    assert schedules["deadline"].hour == {9}
    assert schedules["deadline"].minute == {0}
    assert schedules["admin_report"].hour == {8}
    assert schedules["admin_report"].minute == {0}
    assert schedules["admin_report"].day_of_month == {1}
