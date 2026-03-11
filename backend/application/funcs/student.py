from ..models import *
from .common import application_status
from werkzeug.security import generate_password_hash

def student_count():
    return Student.query.count()

def all_students():
    data = []
    for student in Student.query.all():
        data.append({
            "id" : student.id,
            "email" : student.user.email,
            "name" : student.name,
            "degree" : student.degree,
            "gender" : student.gender,
            "status" : student.status
        })
    return data

def active_student(id):
    student = Student.query.get(id)
    return not(student.status)

def getStudent(id):
    student = Student.query.get(id)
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
        "status" : student.status
    }

def new_student(id, email, password, name, degree, resume, cgpa, gender):
    db.session.add(User(id = id, email = email, password = generate_password_hash(password), role = "student"))
    try: 
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception("e")
    db.session.add(Student(id = id, name = name, degree = degree, resume = resume, cgpa = cgpa, gender = gender))
    db.session.commit()
    return id

def edit_student(id, email=None, password = None, name=None, degree = None, resume = None, cgpa = None, gender = None):
    if not active_student(id):
        raise Exception("You are blocked")
    student = Student.query.get(id)
    if not student:
        raise Exception("Student Not Found")
    
    print(name, email, password, degree, resume, cgpa, gender)
    data = {
        'email' : email, 
        'password' : password, 
        'name' : name,
        "degree" : degree,
        "resume" : resume,
        "cgpa" : cgpa,
        "gender" : gender,
    }
    
    for prop in data.keys():
        if data[prop] != None:
            if prop == 'password':
                student.user.password = generate_password_hash(data[prop])  ## Hash Passwords
            if prop == 'email':
                student.user.email = data[prop]
            setattr(student, prop, data[prop])
            print()
    try: 
        db.session.commit()
    except Exception as e:
        db.session.rollback()
    

def flag_student(id, flag = False):
    student = Student.query.get(id)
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
    
    student = Student.query.get(id)
    if not student :
        return None
    
    data = []
    for drive in student.drives:
        appl = Application.query.get((drive.id, id))
        data.append({
            'updated' : appl.updated,
            'status' : appl.status,
            'drive_id' : drive.id,
            'company' : drive.company.name,
            'title' : drive.title,
            'ctc' : drive.ctc,
            'time' : appl.scheduled
        })
    return data