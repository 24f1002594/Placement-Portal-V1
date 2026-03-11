import os
from datetime import timedelta

class Config():
    DEBUG=False
    SQLALCHEMY_TRACK_MODIFICATIONS=False
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)

class LocalDevelopmentConfig(Config):
    DEBUG=True
    SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///placementDb.sqlite3")
    JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY", "local-development-secret-change-before-deployment")
    EXPORT_FOLDER=os.path.join(os.path.dirname(os.path.dirname(__file__)), "files")
    RESUME_FOLDER=os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads", "resumes")

class DeploymentConfig(Config):
    SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL")
    JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY")
    EXPORT_FOLDER=os.getenv("EXPORT_FOLDER")
    RESUME_FOLDER=os.getenv("RESUME_FOLDER")
