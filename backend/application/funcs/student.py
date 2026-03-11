from ..models import *
from .common import application_status
from werkzeug.security import generate_password_hash
from datetime import datetime, timezone

def student_count():
    return Student.query.count()

def all_students(records=None):
    data = []
    for student in records if records is not None else Student.query.all():
        data.append({
            "id" : student.id,
            "email" : student.user.email,
            "name" : student.name,
            "degree" : student.degree,
            "cgpa": student.cgpa,
            "branch": student.branch,
            "graduation_year": student.graduation_year,
            "gender" : student.gender,
            "status" : student.status
        })
    return data

def active_student(id):
    student = db.session.get(Student, id)
    return bool(student and not student.status)

def getStudent(id):
    student = db.session.get(Student, id)
    if not student:
        return None
    
    return {
        "id" : student.id,
        "email" : student.user.email,
        "name" : student.name,
        "degree" : student.degree,
        "resume" : student.resume,
        "cgpa" : student.cgpa,
        "gender" : student.gender,
        "status" : student.status,
        "branch": student.branch,
        "graduation_year": student.graduation_year,
        "resume_filename": student.resume_filename
    }

def new_student(id, email, password, name, degree, resume, cgpa, gender, branch=None, graduation_year=None):
    db.session.add(User(id=id, email=email, password=generate_password_hash(password), role="student"))
    db.session.add(Student(id=id, name=name, degree=degree, resume=resume, cgpa=cgpa,
                           gender=gender, branch=branch, graduation_year=graduation_year))
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception("Student registration failed") from e
    return id

def edit_student(id, email=None, password=None, name=None, degree=None, resume=None, cgpa=None,
                 gender=None, branch=None, graduation_year=None):
    if not active_student(id):
        raise Exception("You are blocked")
    student = db.session.get(Student, id)
    if not student:
        raise Exception("Student Not Found")
    
    if email and email != student.user.email and User.query.filter_by(email=email).first():
        raise ValueError("Email already in use")
    if cgpa is not None:
        cgpa = float(cgpa)
        if not 4 <= cgpa <= 10:
            raise ValueError("CGPA must be between 4 and 10")
    if graduation_year is not None:
        graduation_year = int(graduation_year)
        if not 2000 <= graduation_year <= 2100:
            raise ValueError("Graduation year is invalid")
    if gender is not None and gender not in (True, False):
        raise ValueError("Gender value is invalid")
    data = {
        'name': name, 'degree': degree, 'resume': resume,
        'cgpa': cgpa, 'gender': gender, 'branch': branch,
        'graduation_year': graduation_year,
    }
    for prop, value in data.items():
        if value is not None:
            setattr(student, prop, value)
    if email:
        student.user.email = email
    if password:
        student.user.password = generate_password_hash(password)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    

def flag_student(id, flag = False):
    student = db.session.get(Student, id)
    try :
        student.status = flag
        if flag :
            for drive in student.drives:
                application_status(drive.id, id, 'cascade_flagged')
        
        db.session.commit()
    
    except Exception as e:
        db.session.rollback()
        raise Exception(e)

    
def student_applications(id):
    if not active_student(id):
        return {
            "You are blocked"
        } , 403
    
    student = db.session.get(Student, id)
    if not student :
        return None
    
    data = []
    for drive in student.drives:
        appl = db.session.get(Application, (drive.id, id))
        data.append({
            'updated' : appl.updated,
            'applied' : appl.dated,
            'status' : appl.status,
            'drive_id' : drive.id,
            'company' : drive.company.name,
            'title' : drive.title,
            'ctc' : drive.ctc,
            'time' : appl.scheduled
        })
    return data


def student_saved_drives(id):
    return [{
        "id": drive.id,
        "title": drive.title,
        "desc": drive.desc,
        "company_name": drive.company.name,
        "company_website": drive.company.website,
        "min_cgpa": drive.min_cgpa,
        "drive_date": drive.drive_date,
        "deadline": drive.deadline,
        "eligible_branches": drive.eligible_branches or "All",
        "eligible_years": drive.eligible_years or "All",
        "preference": drive.preference,
        "ctc": drive.ctc,
    } for drive in Drive.query.join(SavedDrive, SavedDrive.drive_id == Drive.id)
        .filter(SavedDrive.student_id == id, Drive.status == "approved", Drive.deadline >= datetime.now(timezone.utc).replace(tzinfo=None))
        .order_by(SavedDrive.created_at.desc()).all()]
