class Config():
    DEBUG=False
    SQLALCHEMY_TRACK_MODIFICATIONS=False

class LocalDevelopmentConfig(Config):
    DEBUG=True
    SQLALCHEMY_DATABASE_URI="sqlite:///placementDb.sqlite3"
    JWT_SECRET_KEY="random-secret-key-placement-portal"

class DeploymentConfig(Config):
    SQLALCHEMY_DATABASE_URI="sqlite:///placementDb.sqlite3"
    JWT_SECRET_KEY="secretkey"