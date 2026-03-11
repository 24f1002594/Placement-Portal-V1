from flask import current_app as app, jsonify, request, abort, send_from_directory
from .models import *
from flask_jwt_extended import create_access_token, current_user, jwt_required
from .funcs.application import *
from .funcs.company import *
from .funcs.drive import *
from .funcs.student import *
import time
from werkzeug.security import check_password_hash
import random
from celery.result import AsyncResult
from .tasks import csv_report, admin_report, application_update
from .cache import cache

def genId():
    return str(random.randint(11, 99)) + str(random.randint(11, 99)) + str(random.randint(11, 99)) + str(random.randint(11, 99))


## Role Based Access Control(Controlling Decorator)
from functools import wraps

def roles_required(role_list):
    def wrapper(fn):
        @wraps(fn)
        @jwt_required()
        def decorator(*args, **kwargs):
            if current_user.role not in role_list:
                return jsonify(message="Intruders aren't allowed!"), 403
            return fn(*args, **kwargs)
        return decorator
    return wrapper

##Unix Time as String
def unix_time():
    return str(float(time.time()))

## Login
@app.route("/login", methods = ["POST"])
def login():
    email = request.json.get("email" , None)
    password = request.json.get("password", None)

    user = User.query.filter_by(email = email).one_or_none()
    if  not (user and  check_password_hash(user.password, password)):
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

    if current_user.role == 'admin' :
        obj["student_count"] = student_count()
        obj["company_count"] = company_count()
        obj["drive_count"] = drive_count()

    elif current_user.role == 'student' :
        student = Student.query.get(current_user.id)
        obj['name'] = student.name
        obj['degree'] = student.degree
        obj['gender'] = student.gender
        obj["resume"] = student.resume
        obj["cgpa"] = student.cgpa
        obj["status"] = student.status

    elif current_user.role == 'company' :
        company = Company.query.get(current_user.id)
        stats = company_data(current_user.id)
        obj['name'] = company.name
        obj['website'] = company.website
        obj['poc'] = company.poc
        obj['status'] = company.status
        obj['drive_count'] = stats['drive']
        obj['avg_applicants'] = stats['avg_applicants']

    return jsonify(obj)

###Companies
@app.route("/admin/companies", methods = ['GET'])
@roles_required(['admin'])
def companies():
    return jsonify(all_companies())

@app.route('/admin/approve_company/<string:id>', methods = ['GET'])
@roles_required(['admin'])
def approve_company(id):
    company_status(id)
    return jsonify(all_companies())

@app.route('/admin/block_company/<string:id>', methods = ['GET'])
@roles_required(['admin'])
def block_company(id):
    company_status(id, 'flagged')
    return jsonify(all_companies())


###Drives
@app.route("/admin/drives", methods = ['GET'])
@roles_required(['admin'])
def drives():
    return jsonify(all_drives())

@app.route("/admin/drive/<string:id>", methods = ['GET'])
@roles_required(['admin'])
def drive(id):
    return jsonify(get_drive(id))

@app.route("/admin/verify_drive/<string:id>", methods = ['GET'])
@roles_required(['admin'])
def verify_drive(id):
    status = request.args.get('status', type=str)
    if status in ['approved', 'rejected']:
        print(status)
        driveStatus(id, status)
        return jsonify(all_drives())


###Students
@app.route("/admin/students", methods = ['GET'])
@roles_required(['admin'])
def students():
    return jsonify(all_students())

@app.route("/admin/flag_student/<string:id>", methods = ['GET'])
@roles_required(['admin'])
def status_student(id):
    flag = request.args.get('flag', type=bool) ##?flag= ;for false/unblock
    flag_student(id, flag)
    return jsonify(all_students())

###Applications
@app.route("/admin/applications", methods=['GET'])
@roles_required(['admin'])
@cache.cached(timeout=300, key_prefix="applications")  # cache the response globally
def applications():
    return jsonify(all_applications())

########################################################################################################
#Student APIs

@app.route("/student/register", methods = ['POST'])
def reister_student():
    data = request.json
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    degree = data.get('degree')
    resume = data.get('resume')
    cgpa = data.get('cgpa')
    gender = data.get('gender')
    id = 'EMPL'+ genId()
    try:
        new_student(id, email, password, name, degree, resume, cgpa, gender)
    except Exception as e:
        return {"message" : "Something Went Wrong"}, 400
    return {}, 200

@app.route("/student/update", methods = ['POST'])
@roles_required(['student'])
def update_student():
    id = current_user.id
    if not active_student(current_user.id):
        return {
            "err" : "Not Allowed"
        }, 403
    data = request.json
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    degree = data.get('degree')
    resume = data.get('resume')
    cgpa = data.get('cgpa')
    gender = data.get('gender')
    try:
        edit_student(id, email, password, name, degree, resume, cgpa, gender)
    except Exception as e:
        return {"message" : "Something Went Wrong"} , 400
    return whoami()

@app.route("/student/drives", methods = ['GET'])
@roles_required(['student'])
def student_drives():
    if not active_student(current_user.id):
        return {
            "err" : "Not Allowed"
        }, 403
    return jsonify(active_drives())

@app.route("/student/drive/<string:id>", methods = ['GET'])
@roles_required(['student'])
def student_drive(id):
    if not active_student(current_user.id):
        return {
            "err" : "Not Allowed"
        }, 403
    return jsonify(get_drive(id))

@app.route("/student/drive/apply", methods = ['GET'])
@roles_required(['student'])
def drive_apply():
    sid = current_user.id
    if not active_student(sid):
        return {
            "err" : "Not Allowed"
        }, 403
    did = request.args.get("did")
    try:
        applyDrive(did,sid)
        return jsonify(student_applications(sid))

    except Exception as e:

        return {"message" : "Something Went Wrong"},400

@app.route("/student/applications", methods = ['GET'])
@roles_required(['student'])
def drive_status():
    sid = current_user.id
    if not active_student(sid):
        return {
            "err" : "Not Allowed"
        }, 403
    return jsonify(student_applications(sid))

@app.route("/student/report", methods = ['GET'])
@roles_required(['student'])
def report():
    if not active_student(current_user.id):
        return {
            "err" : "Not Allowed"
        }, 403
    res = csv_report.delay(current_user.id)
    return res.id

@app.route("/student/report/<string:id>", methods = ['GET'])
def report_down(id):
    data = AsyncResult(id)
    return send_from_directory("files", data.result)

# testing route
# @app.route("/mail", methods = ['GET'])
# def mail():
#     admin_report.delay()
#     return "Done",200

########################################################################################################
#Company APIs

@app.route("/company/register", methods = ['POST'])
def register_company():
    data = request.json
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    website = data.get('website')
    poc = data.get('poc')
    id = 'RECR'+ genId()
    new_company(id, email, password, name, website, poc)
    return {}, 200

@app.route("/company/update", methods = ['POST'])
@roles_required(['company'])
def update_company():
    id = current_user.id
    if not active_company(id):
        return {
            "err" : "Not Allowed"
        }, 403
    data = request.json
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    website = data.get('website')
    poc = data.get('poc')
    edit_company(id, email, password, name, website, poc)
    return {}, 200

@app.route("/company/new_drive", methods = ['POST'])
@roles_required(['company'])
def newDrive():
    data = request.json
    cid = current_user.id
    if not active_company(cid):
        return {
            "err" : "Not Allowed"
        }, 403
    title = data.get('title')
    desc = data.get('desc')
    pref = data.get('pref')
    min_cgpa = data.get('min_cgpa')
    deadline = data.get('deadline')
    ctc = data.get('ctc')
    did = "DRIV"+genId()
    try :
        new_drive(cid,did,title,desc,pref,min_cgpa,deadline,ctc)
        return jsonify(company_drives(cid))
    except Exception as e:
        print(e)
        return {},400

@app.route("/company/drives", methods = ['GET'])
@roles_required(['company'])
def drives_company():
    id = current_user.id
    if not active_company(id):
        return {
            "err" : "Not Allowed"
        }, 403
    return jsonify(company_drives(id))

@app.route("/company/drive/applicant", methods = ['GET'])
@roles_required(['company'])
def drives_applicant():
    if not active_company(current_user.id):
        return {
            "message" : "Not Allowed"
        }, 403
    did = request.args.get('did')
    return jsonify(drive_applicants(did))

@app.route("/company/drive/applicant/update", methods = ['GET'])
@roles_required(['company'])
def update_applicant():
    did = request.args.get('did')
    sid = request.args.get('sid')
    status = request.args.get('status')
    time = request.args.get("time", None)
    if not active_company(current_user.id):
        return {
            "err" : "Not Allowed"
        }, 403
    if status in ["shortlisted", "selected", 'rejected', 'scheduled']:
        application_status(did, sid, status, time)
        user = User.query.get(sid)
        application_update(user.email, did, status)
        return jsonify(drive_applicants(did))
    return {}, 400