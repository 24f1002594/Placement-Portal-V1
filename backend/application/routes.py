from flask import current_app as app, jsonify, request, send_from_directory, send_file
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
import csv
import io
from .models import *
from flask_jwt_extended import create_access_token, current_user, jwt_required
from .funcs.application import *
from .funcs.company import *
from .funcs.drive import *
from .funcs.student import *
import time
from datetime import datetime, timedelta, timezone
from werkzeug.security import check_password_hash
from werkzeug.security import generate_password_hash
import uuid
import os
import re
import hashlib
import secrets
from werkzeug.utils import secure_filename
from .tasks import csv_report, admin_report, application_update, send_email
from .cache import cache
from .security import limiter
from .funcs.analytics import (
    admin_analytics, ats_score, company_analytics, public_stats, student_analytics,
)
from .funcs.ats import build_recommendations, extract_resume, parse_resume, validate_profile_resume
from .funcs.notifications import announce_to_users, notify_admins, notify_user
from .funcs.pagination import paginate_query, parse_page_window

def genId():
    return uuid.uuid4().hex[:12].upper()

def invalidate_application_cache():
    cache.clear()

def valid_email(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value))


def text_field(payload, key):
    value = payload.get(key)
    return value.strip() if isinstance(value, str) else ""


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


def admin_list_response(query, serializer, legacy_serializer):
    # Preserve the original array response for clients that do not request a
    # page. The React UI opts into this paginated envelope explicitly.
    if not any(key in request.args for key in ("page", "per_page", "q", "status")):
        return jsonify(legacy_serializer())
    search = (request.args.get("q") or "").strip()
    if len(search) > 100:
        return jsonify(message="Search text must be 100 characters or fewer."), 400
    try:
        page, per_page = parse_page_window(request.args.get("page"), request.args.get("per_page"))
    except ValueError as error:
        return jsonify(message=str(error)), 400
    return jsonify(paginate_query(query, page, per_page, lambda item: serializer([item])[0]))


def search_pattern(value):
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


@app.route("/api/public/stats", methods=["GET"])
def placement_public_stats():
    return jsonify(public_stats())


def analytics_date_range():
    return request.args.get("start"), request.args.get("end")


@app.route("/analytics/student", methods=["GET"])
@roles_required(["student"])
def student_analytics_route():
    if not active_student(current_user.id):
        return jsonify(message="Student account is inactive."), 403
    try:
        return jsonify(student_analytics(current_user.id, *analytics_date_range()))
    except ValueError as error:
        return jsonify(message=str(error)), 400


@app.route("/analytics/company", methods=["GET"])
@roles_required(["company"])
def company_analytics_route():
    if not active_company(current_user.id):
        return jsonify(message="Company account is not active."), 403
    try:
        return jsonify(company_analytics(current_user.id, *analytics_date_range()))
    except ValueError as error:
        return jsonify(message=str(error)), 400


@app.route("/analytics/admin", methods=["GET"])
@roles_required(["admin"])
def admin_analytics_route():
    try:
        return jsonify(admin_analytics(*analytics_date_range()))
    except ValueError as error:
        return jsonify(message=str(error)), 400


@app.route("/api/ats/score", methods=["POST"])
def score_resume():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(message="Send resume and job description as JSON."), 400
    resume = payload.get("resume")
    job_description = payload.get("job_description")
    preferences = payload.get("preferences", "")
    if not isinstance(resume, str) or not resume.strip():
        return jsonify(message="Resume text is required."), 400
    if not isinstance(job_description, str) or not job_description.strip():
        return jsonify(message="Job description is required."), 400
    if not isinstance(preferences, str):
        return jsonify(message="Preferred skills must be plain text."), 400
    if len(resume) > 200000 or len(job_description) > 100000 or len(preferences) > 10000:
        return jsonify(message="Please shorten the submitted text and try again."), 413
    # Score in memory only. Do not persist or log submitted resume content.
    response = jsonify(ats_score(resume.strip(), job_description.strip(), preferences.strip()))
    response.headers["Cache-Control"] = "no-store, private"
    return response


@app.route("/api/ats/analyze", methods=["POST"])
def analyze_resume_file():
    resume_file = request.files.get("resume")
    job_description = (request.form.get("job_description") or "").strip()
    preferences = (request.form.get("preferences") or "").strip()
    if not resume_file or not resume_file.filename:
        return jsonify(message="Choose a PDF or DOCX resume file."), 400
    if not job_description:
        return jsonify(message="Job description is required."), 400
    if len(job_description) > 100000 or len(preferences) > 10000:
        return jsonify(message="Please shorten the job description or preferred skills."), 413
    try:
        resume_bytes = resume_file.stream.read(6 * 1024 * 1024 + 1)
        resume_text, file_type = extract_resume(resume_bytes, resume_file.filename)
    except ValueError as error:
        return jsonify(message=str(error)), 400

    # Parsed document content is transient. Nothing in this handler writes it to
    # the database, filesystem, Celery queue, cache, or application logs.
    keywords = ats_score(resume_text, job_description, preferences)
    parsed = parse_resume(resume_text)
    keyword_score = keywords["score"]
    compatibility_score = round(keyword_score * 0.7 + parsed["completeness_score"] * 0.3)
    response = jsonify({
        **keywords,
        "score": compatibility_score,
        "keyword_score": keyword_score,
        "compatibility_score": compatibility_score,
        "score_method": "70% job keyword overlap + 30% resume section completeness",
        "file_type": file_type,
        "parsed": parsed,
        "recommendations": build_recommendations(parsed, keywords["missing"]),
    })
    response.headers["Cache-Control"] = "no-store, private"
    return response

## Login
@app.route("/password-reset/request", methods=["POST"])
@limiter.limit("5 per hour")
def request_password_reset():
    payload = request.get_json(silent=True)
    email = text_field(payload, "email").lower() if isinstance(payload, dict) else ""
    if email and valid_email(email):
        user = User.query.filter_by(email=email).one_or_none()
        if user:
            raw_token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            PasswordResetToken.query.filter_by(user_id=user.id).delete()
            db.session.add(PasswordResetToken(
                token_hash=token_hash, user_id=user.id,
                expires_at=now + timedelta(minutes=20),
            ))
            db.session.commit()
            origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").rstrip("/")
            try:
                send_email(user.email, "Reset your Placement Portal password",
                           f"Use this one-time link within 20 minutes: {origin}/reset-password?token={raw_token}")
            except Exception:
                # Never reveal whether an account exists or include the token in logs.
                failed_token = db.session.get(PasswordResetToken, token_hash)
                if failed_token:
                    db.session.delete(failed_token)
                db.session.commit()
    return jsonify(message="If that account exists, a password reset link will be sent.")


@app.route("/password-reset/confirm", methods=["POST"])
@limiter.limit("10 per hour")
def confirm_password_reset():
    payload = request.get_json(silent=True)
    token = payload.get("token", "") if isinstance(payload, dict) else ""
    password = payload.get("password", "") if isinstance(payload, dict) else ""
    if not isinstance(token, str) or not token or not isinstance(password, str) or len(password) < 8:
        return jsonify(message="Provide a valid reset token and a password of at least 8 characters."), 400
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    reset = PasswordResetToken.query.filter_by(token_hash=token_hash, used_at=None).one_or_none()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if not reset or reset.expires_at.replace(tzinfo=None) <= now:
        return jsonify(message="This reset link is invalid or has expired. Request a new one."), 400
    user = User.query.filter_by(id=reset.user_id).one_or_none()
    if not user:
        return jsonify(message="This reset link is invalid or has expired. Request a new one."), 400
    user.password = generate_password_hash(password)
    user.password_changed_at = now
    user.session_version = int(user.session_version or 0) + 1
    reset.used_at = now
    PasswordResetToken.query.filter(PasswordResetToken.user_id == user.id,
                                    PasswordResetToken.token_hash != token_hash).delete(synchronize_session=False)
    db.session.commit()
    return jsonify(message="Password updated. Sign in with your new password.")


@app.route("/login", methods = ["POST"])
@limiter.limit("10 per minute")
def login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(message="Send email and password as JSON fields."), 400
    email = payload.get("email")
    password = payload.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify(message="Send email and password as text."), 400
    email = email.strip().lower()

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
        student = db.session.get(Student, current_user.id)
        obj['name'] = student.name
        obj['degree'] = student.degree
        obj['gender'] = student.gender
        obj["resume"] = student.resume
        obj["cgpa"] = student.cgpa
        obj["status"] = student.status
        obj["branch"] = student.branch
        obj["graduation_year"] = student.graduation_year
        obj["resume_filename"] = student.resume_filename

    elif current_user.role == 'company' :
        company = db.session.get(Company, current_user.id)
        stats = company_data(current_user.id)
        obj['name'] = company.name
        obj['website'] = company.website
        obj['poc'] = company.poc
        obj['status'] = company.status
        obj['drive_count'] = stats['drive']
        obj['avg_applicants'] = stats['avg_applicants']

    return jsonify(obj)


@app.route("/notifications", methods=["GET"])
@jwt_required()
def list_notifications():
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(
        Notification.created_at.desc()
    ).limit(100).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, read_at=None).count()
    return jsonify({
        "items": [{
            "id": item.id,
            "category": item.category,
            "title": item.title,
            "message": item.message,
            "link": item.link,
            "created_at": item.created_at,
            "read_at": item.read_at,
        } for item in notifications],
        "unread_count": unread_count,
    })


@app.route("/notifications/<string:notification_id>/read", methods=["POST"])
@jwt_required()
def mark_notification_read(notification_id):
    notification = Notification.query.filter_by(id=notification_id, user_id=current_user.id).one_or_none()
    if not notification:
        return jsonify(message="Notification not found."), 404
    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()
    return jsonify(message="Notification marked as read.")


@app.route("/notifications/read-all", methods=["POST"])
@jwt_required()
def mark_all_notifications_read():
    Notification.query.filter_by(user_id=current_user.id, read_at=None).update(
        {Notification.read_at: datetime.now(timezone.utc).replace(tzinfo=None)}, synchronize_session=False
    )
    db.session.commit()
    return jsonify(message="Notifications marked as read.")

###Companies
@app.route("/admin/announcements", methods=['POST'])
@roles_required(['admin'])
def create_announcement():
    data = request.get_json(silent=True) or {}
    title = text_field(data, "title")
    message = text_field(data, "message")
    if not title or len(title) > 160 or not message or len(message) > 1000:
        return jsonify(message="Enter an announcement title (up to 160 characters) and message (up to 1000 characters)."), 400
    try:
        recipients = announce_to_users(title, message)
    except Exception:
        return jsonify(message="The announcement could not be sent. Please try again."), 500
    return jsonify(message="Announcement sent.", recipients=recipients), 201

@app.route("/admin/companies", methods = ['GET'])
@roles_required(['admin'])
def companies():
    query = Company.query.join(User).order_by(Company.name.asc())
    search = (request.args.get("q") or "").strip()
    if search:
        pattern = search_pattern(search)
        query = query.filter(or_(Company.name.ilike(pattern, escape="\\"), User.email.ilike(pattern, escape="\\")))
    if request.args.get("status"):
        query = query.filter(Company.status == request.args["status"])
    return admin_list_response(query, all_companies, all_companies)

@app.route('/admin/approve_company/<string:id>', methods = ['POST'])
@roles_required(['admin'])
def approve_company(id):
    try:
        company_status(id, "approved")
    except ValueError as error:
        return jsonify(message=str(error)), 404
    invalidate_application_cache()
    notify_user(id, "company", "Company account approved", "Your company account has been approved. You can now manage placement drives.", "/company")
    return jsonify(all_companies())

@app.route('/admin/reject_company/<string:id>', methods = ['POST'])
@roles_required(['admin'])
def reject_company(id):
    try:
        company_status(id, "rejected")
    except ValueError as error:
        return jsonify(message=str(error)), 404
    invalidate_application_cache()
    notify_user(id, "company", "Company registration update", "Your company registration was not approved. Contact the placement office if you need more information.", "/company/profile")
    return jsonify(all_companies())

@app.route('/admin/block_company/<string:id>', methods = ['POST'])
@roles_required(['admin'])
def block_company(id):
    try:
        company_status(id, 'flagged')
    except ValueError as error:
        return jsonify(message=str(error)), 404
    invalidate_application_cache()
    return jsonify(all_companies())


###Drives
@app.route("/admin/drives", methods = ['GET'])
@roles_required(['admin'])
def drives():
    query = Drive.query.order_by(Drive.dated.desc())
    search = (request.args.get("q") or "").strip()
    if search:
        pattern = search_pattern(search)
        query = query.filter(or_(Drive.title.ilike(pattern, escape="\\"), Drive.company_id.ilike(pattern, escape="\\")))
    if request.args.get("status"):
        query = query.filter(Drive.status == request.args["status"])
    return admin_list_response(query, all_drives, all_drives)

@app.route("/admin/drive/<string:id>", methods = ['GET'])
@roles_required(['admin'])
def drive(id):
    return jsonify(get_drive(id))

@app.route("/admin/verify_drive/<string:id>", methods = ['POST'])
@roles_required(['admin'])
def verify_drive(id):
    status = (request.get_json(silent=True) or {}).get('status')
    if status in ['approved', 'rejected']:
        try:
            driveStatus(id, status)
        except ValueError as error:
            return jsonify(message=str(error)), 404
        invalidate_application_cache()
        drive_obj = db.session.get(Drive, id)
        if drive_obj and drive_obj.company_id:
            title = "Placement drive approved" if status == "approved" else "Placement drive not approved"
            message = "Your placement drive is approved and visible to eligible students." if status == "approved" else "Your placement drive was not approved. Contact the placement office if you need more information."
            notify_user(drive_obj.company_id, "drive", title, message, "/company/drives")
        return jsonify(all_drives())
    return jsonify(message="Status must be approved or rejected"), 400


###Students
@app.route("/admin/students", methods = ['GET'])
@roles_required(['admin'])
def students():
    query = Student.query.join(User).order_by(Student.name.asc())
    search = (request.args.get("q") or "").strip()
    if search:
        pattern = search_pattern(search)
        query = query.filter(or_(Student.name.ilike(pattern, escape="\\"), Student.id.ilike(pattern, escape="\\"), User.email.ilike(pattern, escape="\\"), Student.degree.ilike(pattern, escape="\\")))
    if request.args.get("status") == "active":
        query = query.filter(Student.status.is_(False))
    elif request.args.get("status") == "inactive":
        query = query.filter(Student.status.is_(True))
    return admin_list_response(query, all_students, all_students)

@app.route("/admin/flag_student/<string:id>", methods = ['POST'])
@roles_required(['admin'])
def status_student(id):
    flag = (request.get_json(silent=True) or {}).get('flag', False) is True
    if not db.session.get(Student, id):
        return jsonify(message="Student not found"), 404
    flag_student(id, flag)
    invalidate_application_cache()
    return jsonify(all_students())

###Applications
@app.route("/admin/applications", methods=['GET'])
@roles_required(['admin'])
def applications():
    query = Application.query.order_by(Application.updated.desc())
    search = (request.args.get("q") or "").strip()
    if search:
        pattern = search_pattern(search)
        query = query.filter(or_(Application.student_id.ilike(pattern, escape="\\"), Application.drive_id.ilike(pattern, escape="\\")))
    if request.args.get("status"):
        query = query.filter(Application.status == request.args["status"])
    return admin_list_response(query, all_applications, all_applications)

########################################################################################################
#Student APIs

@app.route("/student/register", methods = ['POST'])
def reister_student():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message="Send student details as a JSON object."), 400
    name = text_field(data, 'name')
    email = text_field(data, 'email').lower()
    password = data.get('password')
    degree = text_field(data, 'degree')
    resume = text_field(data, 'resume')
    cgpa = data.get('cgpa')
    gender = data.get('gender')
    branch = text_field(data, 'branch')
    graduation_year = data.get('graduation_year')
    try:
        cgpa = float(cgpa)
        graduation_year = int(graduation_year) if graduation_year not in (None, '') else None
    except (TypeError, ValueError):
        return jsonify(message="CGPA and graduation year must be valid numbers"), 400
    if not isinstance(password, str) or not all([name, email, password, degree, branch]) or not valid_email(email):
        return jsonify(message="Enter a valid email and complete all required fields"), 400
    if len(password) < 8 or gender not in (True, False) or not (4 <= cgpa <= 10):
        return jsonify(message="Complete all required fields and provide CGPA from 4 to 10"), 400
    if graduation_year is None or graduation_year < 2000 or graduation_year > 2100:
        return jsonify(message="Provide a valid graduation year"), 400
    if User.query.filter_by(email=email).first():
        return jsonify(message="An account with this email already exists"), 409
    id = 'EMPL'+ genId()
    try:
        new_student(id, email, password, name, degree, resume, cgpa, gender, branch, graduation_year)
    except Exception:
        return jsonify(message="Registration failed. Check the supplied details."), 400
    return {}, 200

@app.route("/student/update", methods = ['POST'])
@roles_required(['student'])
def update_student():
    id = current_user.id
    if not active_student(current_user.id):
        return {
            "err" : "Not Allowed"
        }, 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message="Send profile updates as a JSON object."), 400
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    degree = data.get('degree')
    resume = data.get('resume')
    cgpa = data.get('cgpa')
    gender = data.get('gender')
    branch = data.get('branch')
    graduation_year = data.get('graduation_year')
    if email and not valid_email(email):
        return jsonify(message="Enter a valid email address"), 400
    if password and len(password) < 8:
        return jsonify(message="Password must contain at least 8 characters"), 400
    try:
        edit_student(id, email, password, name, degree, resume, cgpa, gender, branch, graduation_year)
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
    drive_obj = db.session.get(Drive, id)
    if not drive_obj or drive_obj.status != "approved":
        return jsonify(message="Drive not found"), 404
    return jsonify(get_drive(id))

@app.route("/student/drive/apply", methods = ['POST'])
@roles_required(['student'])
def drive_apply():
    sid = current_user.id
    if not active_student(sid):
        return {
            "err" : "Not Allowed"
        }, 403
    data = request.get_json(silent=True) or {}
    did = data.get("did") or request.args.get("did")
    try:
        drive_obj = db.session.get(Drive, did)
        if not drive_obj or drive_obj.status != "approved":
            return jsonify(message="This drive is not open for applications"), 400
        if drive_obj.deadline.replace(tzinfo=None) < datetime.now(timezone.utc).replace(tzinfo=None):
            return jsonify(message="The application deadline has passed"), 400
        student_obj = db.session.get(Student, sid)
        if float(student_obj.cgpa) < float(drive_obj.min_cgpa):
            return jsonify(message="You do not meet this drive's CGPA requirement"), 400
        branches = [value.strip().lower() for value in (drive_obj.eligible_branches or "All").split(",")]
        years = [value.strip() for value in (drive_obj.eligible_years or "All").split(",")]
        if "all" not in branches and (student_obj.branch or "").strip().lower() not in branches:
            return jsonify(message="Your branch is not eligible for this drive"), 400
        if "All" not in years and str(student_obj.graduation_year or "") not in years:
            return jsonify(message="Your graduation year is not eligible for this drive"), 400
        if db.session.get(Application, (did, sid)):
            return jsonify(message="You have already applied to this drive"), 409
        applyDrive(did,sid)
        invalidate_application_cache()
        if drive_obj.company_id:
            notify_user(drive_obj.company_id, "application", "New student application", f"A student applied to {drive_obj.title}.", f"/company/drives/{drive_obj.id}/applicants")
        return jsonify(student_applications(sid))

    except IntegrityError:
        db.session.rollback()
        return jsonify(message="You have already applied to this drive"), 409
    except Exception:
        return jsonify(message="Unable to submit this application"), 400

@app.route("/student/applications", methods = ['GET'])
@roles_required(['student'])
def drive_status():
    sid = current_user.id
    if not active_student(sid):
        return {
            "err" : "Not Allowed"
        }, 403
    return jsonify(student_applications(sid))


@app.route("/student/saved", methods=["GET"])
@roles_required(["student"])
def list_saved_drives():
    if not active_student(current_user.id):
        return jsonify(message="Student account is inactive."), 403
    return jsonify(student_saved_drives(current_user.id))


@app.route("/student/saved/<string:drive_id>", methods=["POST", "DELETE"])
@roles_required(["student"])
def save_drive(drive_id):
    if not active_student(current_user.id):
        return jsonify(message="Student account is inactive."), 403
    drive_obj = Drive.query.filter_by(id=drive_id, status="approved").one_or_none()
    if not drive_obj:
        return jsonify(message="Drive not found."), 404
    saved = db.session.get(SavedDrive, (current_user.id, drive_id))
    if request.method == "DELETE":
        if saved:
            db.session.delete(saved)
            db.session.commit()
        return jsonify(message="Drive removed from saved items.")
    if not saved:
        db.session.add(SavedDrive(student_id=current_user.id, drive_id=drive_id))
        db.session.commit()
    return jsonify(message="Drive saved.", saved=True), 201


@app.route("/student/applications/<string:drive_id>/withdraw", methods=["POST"])
@roles_required(["student"])
def withdraw_application(drive_id):
    if not active_student(current_user.id):
        return jsonify(message="Student account is inactive."), 403
    application = Application.query.filter_by(drive_id=drive_id, student_id=current_user.id).one_or_none()
    if not application:
        return jsonify(message="Application not found."), 404
    if application.status != "applied":
        return jsonify(message="Applications can only be withdrawn before review."), 409
    application_status(drive_id, current_user.id, "withdrawn")
    invalidate_application_cache()
    return jsonify(message="Application withdrawn.")


@app.route("/student/applications/<string:drive_id>/offer", methods=["POST"])
@roles_required(["student"])
def respond_to_offer(drive_id):
    if not active_student(current_user.id):
        return jsonify(message="Student account is inactive."), 403
    application = Application.query.filter_by(drive_id=drive_id, student_id=current_user.id).one_or_none()
    if not application:
        return jsonify(message="Application not found."), 404
    response = (request.get_json(silent=True) or {}).get("response")
    status = {"accept": "offer_accepted", "decline": "offer_declined"}.get(response)
    if not status:
        return jsonify(message="Response must be accept or decline."), 400
    if application.status != "offered":
        return jsonify(message="There is no offer awaiting a response."), 409
    application_status(drive_id, current_user.id, status)
    invalidate_application_cache()
    return jsonify(message="Offer accepted." if response == "accept" else "Offer declined.", status=status)

@app.route("/student/report", methods = ['POST'])
@roles_required(['student'])
def report():
    if not active_student(current_user.id):
        return {
            "err" : "Not Allowed"
        }, 403
    job_id = uuid.uuid4().hex
    job = ExportJob(id=job_id, student_id=current_user.id, status="queued")
    db.session.add(job)
    db.session.commit()
    csv_report.apply_async(args=[current_user.id, job_id], task_id=job_id)
    return jsonify(job_id=job_id, status="queued"), 202

@app.route("/student/report/<string:id>", methods = ['GET'])
@roles_required(['student'])
def report_down(id):
    if not active_student(current_user.id):
        return jsonify(message="Student account is inactive"), 403
    job = ExportJob.query.filter_by(id=id, student_id=current_user.id).one_or_none()
    if not job:
        return jsonify(message="Export not found"), 404
    if job.status != "completed" or not job.filename:
        return jsonify(message="Export is not ready", status=job.status), 202
    return send_from_directory(app.config["EXPORT_FOLDER"], job.filename, as_attachment=True)

@app.route("/student/report/status/<string:id>", methods=['GET'])
@roles_required(['student'])
def report_status(id):
    if not active_student(current_user.id):
        return jsonify(message="Student account is inactive"), 403
    job = ExportJob.query.filter_by(id=id, student_id=current_user.id).one_or_none()
    if not job:
        return jsonify(message="Export not found"), 404
    return jsonify(id=job.id, status=job.status, error=job.error,
                   download_url=f"/student/report/{job.id}" if job.status == "completed" else None)

@app.route("/student/resume", methods=['POST'])
@roles_required(['student'])
def upload_resume():
    if not active_student(current_user.id):
        return jsonify(message="Account is inactive"), 403
    file = request.files.get("resume")
    if not file or not file.filename:
        return jsonify(message="Choose a resume file"), 400
    filename = secure_filename(file.filename)
    extension = os.path.splitext(filename)[1].lower()
    if extension not in {".pdf", ".doc", ".docx"}:
        return jsonify(message="Resume must be a PDF or Word document"), 400
    resume_bytes = file.stream.read(6 * 1024 * 1024 + 1)
    try:
        validate_profile_resume(resume_bytes, extension)
    except ValueError as error:
        return jsonify(message=str(error)), 400
    os.makedirs(app.config["RESUME_FOLDER"], exist_ok=True)
    stored = f"{current_user.id}_{uuid.uuid4().hex}{extension}"
    stored_path = os.path.join(app.config["RESUME_FOLDER"], stored)
    try:
        with open(stored_path, "wb") as resume_output:
            resume_output.write(resume_bytes)
        db.session.get(Student, current_user.id).resume_filename = stored
        db.session.commit()
    except Exception:
        db.session.rollback()
        try:
            os.remove(stored_path)
        except FileNotFoundError:
            pass
        raise
    return jsonify(resume_filename=stored), 200

@app.route("/company/drive/<string:drive_id>/resume/<string:student_id>", methods=['GET'])
@roles_required(['company'])
def download_applicant_resume(drive_id, student_id):
    if not active_company(current_user.id):
        return jsonify(message="Company account is inactive"), 403
    drive_obj = Drive.query.filter_by(id=drive_id, company_id=current_user.id).one_or_none()
    if not drive_obj:
        return jsonify(message="Drive not found"), 404
    application = db.session.get(Application, (drive_id, student_id))
    student = db.session.get(Student, student_id)
    if not application or not student or not student.resume_filename:
        return jsonify(message="Resume not found"), 404
    return send_from_directory(app.config["RESUME_FOLDER"], student.resume_filename, as_attachment=True)

# testing route
# @app.route("/mail", methods = ['GET'])
# def mail():
#     admin_report.delay()
#     return "Done",200

########################################################################################################
#Company APIs

@app.route("/company/register", methods = ['POST'])
def register_company():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message="Send company details as a JSON object."), 400
    name = text_field(data, 'name')
    email = text_field(data, 'email').lower()
    password = data.get('password')
    website = text_field(data, 'website')
    poc = text_field(data, 'poc')
    if not isinstance(password, str) or not all([name, email, password, website, poc]) or not valid_email(email):
        return jsonify(message="Complete all company registration fields"), 400
    if len(password) < 8 or not website.startswith(("https://", "http://")):
        return jsonify(message="Use a password of at least 8 characters and a valid website URL"), 400
    if User.query.filter_by(email=email).first():
        return jsonify(message="An account with this email already exists"), 409
    id = 'RECR'+ genId()
    try:
        new_company(id, email, password, name, website, poc)
    except Exception:
        return jsonify(message="Company registration failed"), 400
    notify_admins("company", "Company registration received", "A new company is waiting for placement office review.", "/admin/companies")
    return {}, 200

@app.route("/company/update", methods = ['POST'])
@roles_required(['company'])
def update_company():
    id = current_user.id
    if not active_company(id):
        return {
            "err" : "Not Allowed"
        }, 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message="Send profile updates as a JSON object."), 400
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    website = data.get('website')
    poc = data.get('poc')
    if email and not valid_email(email):
        return jsonify(message="Enter a valid email address"), 400
    if password and len(password) < 8:
        return jsonify(message="Password must contain at least 8 characters"), 400
    if website and not website.startswith(("https://", "http://")):
        return jsonify(message="Website must start with http:// or https://"), 400
    try:
        edit_company(id, email, password, name, website, poc)
    except ValueError as error:
        return jsonify(message=str(error)), 409
    except Exception:
        return jsonify(message="Company profile could not be updated"), 400
    return {}, 200

@app.route("/company/new_drive", methods = ['POST'])
@roles_required(['company'])
def newDrive():
    data = request.get_json(silent=True) or {}
    cid = current_user.id
    if not active_company(cid):
        return {
            "err" : "Not Allowed"
        }, 403
    title = data.get('title')
    desc = data.get('desc')
    pref = data.get('pref') or ""
    min_cgpa = data.get('min_cgpa')
    deadline = data.get('deadline')
    ctc = data.get('ctc')
    eligible_branches = data.get('eligible_branches', 'All')
    eligible_years = data.get('eligible_years', 'All')
    drive_date = data.get('drive_date')
    did = "DRIV"+genId()
    try :
        new_drive(cid,did,title,desc,pref,min_cgpa,deadline,ctc,eligible_branches,eligible_years,drive_date)
        notify_admins("drive", "Placement drive needs review", "A company submitted a new placement drive for approval.", "/admin/drives")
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


@app.route("/company/drives/<string:drive_id>", methods=["PATCH"])
@roles_required(["company"])
def edit_company_drive(drive_id):
    if not active_company(current_user.id):
        return jsonify(message="Company account is not active."), 403
    drive_obj = Drive.query.filter_by(id=drive_id, company_id=current_user.id).one_or_none()
    if not drive_obj:
        return jsonify(message="Drive not found."), 404
    if drive_obj.status != "unapproved":
        return jsonify(message="Only drives awaiting review can be edited."), 409
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message="Send drive details as a JSON object."), 400
    title = data.get("title")
    description = data.get("desc")
    preference = data.get("pref", "")
    branches = data.get("eligible_branches", "All")
    years = data.get("eligible_years", "All")
    try:
        min_cgpa = float(data.get("min_cgpa"))
        ctc = float(data.get("ctc"))
        deadline = datetime.fromisoformat(str(data.get("deadline", "")).replace("Z", "+00:00"))
        drive_date = datetime.fromisoformat(str(data.get("drive_date", "")).replace("Z", "+00:00")) if data.get("drive_date") else None
    except (TypeError, ValueError):
        return jsonify(message="Enter valid CGPA, compensation, and drive dates."), 400
    if not isinstance(title, str) or not title.strip() or len(title) > 160 or not isinstance(description, str) or not description.strip():
        return jsonify(message="A job title and description are required."), 400
    if not isinstance(preference, str) or not isinstance(branches, str) or not isinstance(years, str):
        return jsonify(message="Skills, branches, and graduation years must be text."), 400
    if not 4 <= min_cgpa <= 10 or ctc <= 0:
        return jsonify(message="CGPA must be 4–10 and compensation must be positive."), 400
    if deadline.tzinfo:
        deadline = deadline.astimezone(timezone.utc).replace(tzinfo=None)
    if deadline <= datetime.now(timezone.utc).replace(tzinfo=None):
        return jsonify(message="Application deadline must be in the future."), 400
    if drive_date:
        if drive_date.tzinfo:
            drive_date = drive_date.astimezone(timezone.utc).replace(tzinfo=None)
        if drive_date.date() < datetime.now(timezone.utc).replace(tzinfo=None).date():
            return jsonify(message="Placement drive date cannot be in the past."), 400
    drive_obj.title = title.strip()
    drive_obj.desc = description.strip()
    drive_obj.preference = preference.strip()
    drive_obj.min_cgpa = min_cgpa
    drive_obj.ctc = ctc
    drive_obj.deadline = deadline
    drive_obj.drive_date = drive_date
    drive_obj.eligible_branches = branches.strip() or "All"
    drive_obj.eligible_years = years.strip() or "All"
    db.session.commit()
    return jsonify(message="Drive updated and remains pending placement office approval.")


@app.route("/company/drives/<string:drive_id>/close", methods=["POST"])
@roles_required(["company"])
def close_company_drive(drive_id):
    if not active_company(current_user.id):
        return jsonify(message="Company account is not active."), 403
    drive_obj = Drive.query.filter_by(id=drive_id, company_id=current_user.id).one_or_none()
    if not drive_obj:
        return jsonify(message="Drive not found."), 404
    if drive_obj.status != "approved":
        return jsonify(message="Only approved open drives can be closed."), 409
    drive_obj.status = "closed"
    db.session.commit()
    invalidate_application_cache()
    return jsonify(message="Drive closed.")

@app.route("/company/drive/applicant", methods = ['GET'])
@roles_required(['company'])
def drives_applicant():
    if not active_company(current_user.id):
        return {
            "message" : "Not Allowed"
        }, 403
    did = request.args.get('did')
    drive_obj = Drive.query.filter_by(id=did, company_id=current_user.id).one_or_none()
    if not drive_obj:
        return jsonify(message="Drive not found"), 404
    return jsonify(drive_applicants(did))

@app.route("/company/drives/<drive_id>/applicants/export", methods=['GET'])
@roles_required(['company'])
def export_drive_applicants(drive_id):
    if not active_company(current_user.id):
        return jsonify(message="Company account is not active."), 403
    drive_obj = Drive.query.filter_by(id=drive_id, company_id=current_user.id).one_or_none()
    if not drive_obj:
        return jsonify(message="Drive not found."), 404
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Student ID", "Name", "Email", "Degree", "Branch", "Graduation year", "CGPA", "Status", "Interview time"])
    applicants = drive_applicants(drive_id)
    emails = dict(User.query.filter(User.id.in_([applicant["student_id"] for applicant in applicants])).with_entities(User.id, User.email).all()) if applicants else {}
    for applicant in applicants:
        values = [applicant.get("student_id"), applicant.get("name"), emails.get(applicant.get("student_id")), applicant.get("degree"), applicant.get("branch"), applicant.get("graduation_year"), applicant.get("cgpa"), applicant.get("status"), applicant.get("time")]
        writer.writerow([("'" + str(value)) if isinstance(value, str) and value.startswith(("=", "+", "-", "@")) else value for value in values])
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode("utf-8-sig")), mimetype="text/csv", as_attachment=True, download_name=f"{secure_filename(drive_obj.title) or 'drive'}-applicants.csv")

@app.route("/company/drives/<drive_id>/applicants/bulk", methods=['POST'])
@roles_required(['company'])
def bulk_update_drive_applicants(drive_id):
    if not active_company(current_user.id):
        return jsonify(message="Company account is not active."), 403
    drive_obj = Drive.query.filter_by(id=drive_id, company_id=current_user.id).one_or_none()
    if not drive_obj:
        return jsonify(message="Drive not found."), 404
    data = request.get_json(silent=True) or {}
    student_ids = data.get("student_ids")
    status = data.get("status")
    if not isinstance(student_ids, list) or not student_ids or len(student_ids) > 100 or any(not isinstance(value, str) for value in student_ids) or len(set(student_ids)) != len(student_ids):
        return jsonify(message="Select between 1 and 100 unique applicants."), 400
    if status not in {"shortlisted", "rejected"}:
        return jsonify(message="Bulk updates support shortlist or reject."), 400
    applications = Application.query.filter_by(drive_id=drive_id).filter(Application.student_id.in_(student_ids)).all()
    if len(applications) != len(student_ids):
        return jsonify(message="One or more applicants do not belong to this drive."), 404
    invalid = [application.student_id for application in applications if application.status != "applied"]
    if invalid:
        return jsonify(message="Bulk shortlist/reject is only available for applicants still marked applied.", invalid_student_ids=invalid), 409
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for application in applications:
        application.status = status
        application.updated = now
        db.session.add(Notification(
            id=uuid.uuid4().hex,
            user_id=application.student_id,
            category="application",
            title="Application status updated",
            message=f"Your application for {drive_obj.title} is now {status}.",
            link="/student/applications",
            created_at=now,
        ))
    db.session.commit()
    invalidate_application_cache()
    return jsonify(message=f"{len(applications)} applications updated.", updated=len(applications), applicants=drive_applicants(drive_id))

@app.route("/company/drive/applicant/update", methods = ['POST'])
@roles_required(['company'])
def update_applicant():
    data = request.get_json(silent=True) or {}
    did = data.get('did') or request.args.get('did')
    sid = data.get('sid') or request.args.get('sid')
    status = data.get('status') or request.args.get('status')
    time = data.get("time") or request.args.get("time")
    if not active_company(current_user.id):
        return {
            "err" : "Not Allowed"
        }, 403
    drive_obj = Drive.query.filter_by(id=did, company_id=current_user.id).one_or_none()
    appl = db.session.get(Application, (did, sid)) if did and sid else None
    if not drive_obj or not appl:
        return jsonify(message="Application not found for this company"), 404
    if status in ["shortlisted", "selected", "offered", 'rejected', 'scheduled']:
        try:
            application_status(did, sid, status, time)
        except Exception:
            return jsonify(message="Invalid status transition or interview time"), 400
        user = db.session.get(User, sid)
        title = "Placement offer received" if status == "offered" else "Application status updated"
        notify_user(sid, "application", title, f"Your application for {drive_obj.title} is now {status.replace('_', ' ')}.", "/student/applications")
        application_update.delay(user.email, did, status)
        invalidate_application_cache()
        return jsonify(drive_applicants(did))
    return {}, 400
