from flask import current_app as app, jsonify, request, abort
from .models import *
from flask_jwt_extended import create_access_token, current_user, jwt_required

## Role Based Access Control
def roles_required(role_list):
    def wrapper(fn):
        @jwt_required
        def decorator(*args, **kwargs):
            if current_user.role not in role_list:
                return jsonify(message = "Intruders aren't allowed!"), 403
            return fn(*args, **kwargs)
        return decorator
    return wrapper

## Login
@app.route("/login", methods = ["POST"])
def login():
    if request.method == "POST":
        email = request.json.get("email" , None)
        password = request.json.get("password", None)

        user = User.query.filter_by(email = email).one_or_none()
        if  not (user and  user.password == password):
            return jsonify("Wrong Credentials"), 401

        access_token = create_access_token(identity=user)
        return jsonify(access_token=access_token)
    
@app.route("/whoami", methods = ["GET"])
@jwt_required()
def whoami():
    obj = {}
    obj['id'] = current_user.id
    obj['email'] = current_user.email
    obj['role'] = current_user.role

    if current_user.role == 'student' :
        student = Student.query.filter_by(id = current_user.id)
        obj['name'] = student.name
        obj['degree'] = student.degree
        obj['dob'] = student.dob
        obj['gender'] = student.gender
        obj['batch'] = student.batch


    elif current_user.role == 'company' :
        company = Company.query.filter_by(id = current_user.id)
        obj['name'] = company.name
        obj['site'] = company.site
        obj['poc'] = company.poc
        obj['status'] = company.status

    return jsonify(obj)