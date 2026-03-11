import os
from werkzeug.security import generate_password_hash

from application.database import db
from application.models import User


def seed_database():
    """Create the schema and ensure the single institute admin exists.

    This function is safe to call on every local startup; it never drops user data.
    """
    db.create_all()
    admin = User.query.filter_by(role="admin").first()
    if admin:
        return admin

    email = os.getenv("ADMIN_EMAIL", "admin@portal.com").strip().lower()
    password = os.getenv("ADMIN_PASSWORD", "admin123")
    if User.query.filter_by(email=email).first():
        raise RuntimeError("ADMIN_EMAIL is already registered to a non-admin account")
    admin = User(
        id="ADMIN-PLACEMENT-CELL",
        email=email,
        password=generate_password_hash(password),
        role="admin",
    )
    db.session.add(admin)
    db.session.commit()
    return admin
