from flask_jwt_extended import JWTManager
from application.models import User
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

jwt = JWTManager()
limiter = Limiter(key_func=get_remote_address, default_limits=[])

@jwt.user_identity_loader
def load(user):
    return user.id

@jwt.additional_claims_loader
def add_session_version(user):
    return {"session_version": int(user.session_version or 0)}

@jwt.user_lookup_loader
def user_lookup_callback(_jwt_header, jwt_data):
    identity = jwt_data['sub']
    return User.query.filter_by(id = identity).one_or_none()

@jwt.token_in_blocklist_loader
def password_reset_revokes_previous_sessions(_jwt_header, jwt_data):
    user = User.query.filter_by(id=jwt_data.get("sub")).one_or_none()
    return user is None or int(jwt_data.get("session_version", 0)) != int(user.session_version or 0)
