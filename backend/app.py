from flask import Flask
from application.config import LocalDevelopmentConfig
from application.database import db
from application.security import jwt
from seed import seed_database
from flask_cors import CORS
from application.celery_init import celery_init_app
from celery.schedules import crontab
from application.tasks import *
from application.cache import cache
from datetime import datetime

def create_app():
    app = Flask(__name__)
    app.config.from_object(LocalDevelopmentConfig)
    db.init_app(app)
    jwt.init_app(app)
    CORS(app)
    app.app_context().push()
    return app


app = create_app()

app.config["CACHE_TYPE"] = "RedisCache"
app.config["CACHE_REDIS_URL"] = "redis://localhost:6379/0"
app.config["CACHE_DEFAULT_TIMEOUT"] = 300

cache.init_app(app)

celery = celery_init_app(app)
celery.autodiscover_tasks()

#backend jobs
@celery.on_after_finalize.connect
def setup_periodic_tasks(sender, **kwargs):
    sender.add_periodic_task(
        crontab(),
        deadline.s()
    )
    sender.add_periodic_task(
        crontab(),
        admin_report.s()
    )

app.config["JWT_ACCESS_TOKEN_EXPIRES"] = False ## Remove this later

from application.routes import *


if __name__ == "__main__":
    # db.drop_all()
    # db.create_all()
    # seed_database()
    # db.session.add(User(id = "ADM0001", email = 'admin@plcmt.com' , password = "admin", role = "admin"))
    # db.session.commit()

    app.run()

