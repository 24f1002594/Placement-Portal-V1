from flask import Flask
from application.config import LocalDevelopmentConfig
from application.database import db
from application.models import User
from application.security import jwt
from seed import seed_database
from flask_cors import CORS


def create_app():
    app = Flask(__name__)
    app.config.from_object(LocalDevelopmentConfig)
    db.init_app(app)
    jwt.init_app(app)
    CORS(app)
    app.app_context().push()
    return app

app = create_app()

app.config["JWT_ACCESS_TOKEN_EXPIRES"] = False ## Remove this later


from application.routes import *

if __name__ == "__main__":
    # db.drop_all()
    # db.create_all()
    # seed_database()
    # db.session.add(User(id = "ADM0001", email = 'admin@plcmt.com' , password = "admin", role = "admin"))
    # db.session.commit()

    app.run()

@app.route("/")
def hello_world():
    return "<p>Hello, World!</p>"