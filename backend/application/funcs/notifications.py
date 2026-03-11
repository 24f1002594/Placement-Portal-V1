"""Persist small, user-scoped notices derived from real portal events."""

from datetime import datetime, timezone
import uuid

from ..database import db
from ..models import Notification, User


def notify_user(user_id, category, title, message, link=None):
    if link and (not link.startswith("/") or link.startswith("//")):
        link = None
    notification = Notification(
        id=uuid.uuid4().hex,
        user_id=user_id,
        category=category[:40],
        title=title[:160],
        message=message[:1000],
        link=link[:300] if link else None,
        created_at=datetime.now(timezone.utc),
    )
    db.session.add(notification)
    try:
        db.session.commit()
        return notification
    except Exception:
        db.session.rollback()
        # A notification is secondary to the portal workflow. Never log its
        # message or any user-provided resume/application content.
        return None


def notify_admins(category, title, message, link=None):
    admin_ids = [row.id for row in User.query.filter_by(role="admin").with_entities(User.id).all()]
    if not admin_ids:
        return
    if link and (not link.startswith("/") or link.startswith("//")):
        link = None
    notices = [Notification(
        id=uuid.uuid4().hex,
        user_id=admin_id,
        category=category[:40],
        title=title[:160],
        message=message[:1000],
        link=link[:300] if link else None,
        created_at=datetime.now(timezone.utc),
    ) for admin_id in admin_ids]
    db.session.add_all(notices)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()


def announce_to_users(title, message):
    recipients = User.query.filter(User.role.in_(["student", "company"])).with_entities(User.id).all()
    created_at = datetime.now(timezone.utc)
    notices = [Notification(
        id=uuid.uuid4().hex,
        user_id=user_id,
        category="announcement",
        title=title[:160],
        message=message[:1000],
        created_at=created_at,
    ) for (user_id,) in recipients]
    db.session.add_all(notices)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return len(notices)
