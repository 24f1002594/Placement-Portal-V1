from ..models import *

def all_students():
    data = []
    for student in Student.query.all():
        data.append({
            "id" : student.id,
            "name" : student.name,
            "degree" : student.degree,
            "gender" : student.gender,
            "status" : student.status
        })
    return data

def get_student(id):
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
    db.session.add(User(id = id, email = email, password = password, role = "student"))
    try: 
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception("e")
    db.session.add(Student(id = id, name = name, degree = degree, resume = resume, cgpa = cgpa, gender = gender))
    db.session.commit()
    return id

def edit_student(id, email=None, password = None, name=None, degree = None, resume = None, cgpa = None, gender = None, status = None):
    student = Student.query.get(id)
    if not student:
        raise Exception("Company Not Found")
    
    data = {
        'email' : email, 
        'password' : password, 
        'name' : name,
        "degree" : degree,
        "resume" : resume,
        "cgpa" : cgpa,
        "gender" : gender,
        'status' : status
    }
    
    for prop in data.keys():
        if not data[prop]:
            if prop == 'password':
                student.user.password = data[prop]  ## Hash Passwords
            if prop == 'email':
                student.user.email = data[prop]
            student.prop = data[prop]
    try: 
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception("e")