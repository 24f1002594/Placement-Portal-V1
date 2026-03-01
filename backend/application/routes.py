from flask import current_app as app, jsonify, request, abort
from .models import *
from flask_jwt_extended import create_access_token, current_user, jwt_required
from .funcs.application import *
from .funcs.company import *
from .funcs.drive import *
from .funcs.student import *
import time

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

##Unix Time as String
def unix_time():
    return str(float(time.time()))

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

###Companies
@app.route("/companies", methods = ['GET'])
@roles_required(['admin'])
def companies():
    return jsonify(all_companies())

@app.route('/company/<int:id>', methods = ['GET'])
@roles_required(['admin'])
def company(id):
    return jsonify(get_company(id))

@app.route('/approve_company/<int:id>', methods = ['GET'])
@roles_required(['admin'])
def approve_company(id):
    company_status(id)
    return jsonify(all_companies())

@app.route('/block_company/<int:id>', methods = ['GET'])
@roles_required(['admin'])
def block_company(id):
    company_status(id, 'flagged')
    return jsonify(all_companies())


###Drives
@app.route("/drives", methods = ['GET'])
@roles_required(['admin'])
def drives():
    return jsonify(all_drives())

@app.route("/drive/<int:id>", methods = ['GET'])
@roles_required(['admin'])
def drive(id):
    return jsonify(get_drive(id))

@app.route("/verify_drive/<int:id>", methods = ['GET'])
@roles_required(['admin'])
def verify_drive(id):
    status = request.args.get('status', type=str)
    if status in ['approved', 'rejected']:
        drive_status(id, status)
        return jsonify(all_drives())
    return "Something Went Wrong", 400


###Students
@app.route("/students", methods = ['GET'])
@roles_required(['admin'])
def students():
    return jsonify(all_students())

@app.route("/student/<int:id>", methods = ['GET'])
@roles_required(['admin'])
def student(id):
    return jsonify(get_student(id))

@app.route("/status_student/<int:id>", methods = ['GET'])
@roles_required(['admin'])
def status_student(id):
    status = request.args.get('status', type=bool)
    flag_student(id, status)
    return jsonify(all_students())


###Student

@app.route("/student/register", method = ['POST'])
def reister_student():
    data = request.json()
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    degree = data.get('degree')
    resume = data.get('resume')
    cgpa = data.get('cgpa')
    gender = data.get('gender')
    id = 'COMP'+unix_time()
    new_student(id, email, password, name, degree, resume, cgpa, gender)
    return , 200