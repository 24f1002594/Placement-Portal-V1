from ..models import *
from .student import *
from .drive import active_drive
from sqlalchemy.exc import IntegrityError

def all_applications(records=None):
    data = []
    for appl in records if records is not None else Application.query.all():
        data.append({
            "drive_id" : appl.drive_id,
            "student_id" : appl.student_id,
            "status" : appl.status,
            "updated" : appl.updated
        })
    return data

def applyDrive(did, sid):
    try:
        if active_student(sid) and active_drive(did):
            db.session.add(Application(drive_id = did, student_id=sid))
            db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise
    except Exception as e:
        db.session.rollback()
        raise Exception(e)
    
def get_applicant(sid):
    student = db.session.get(Student, sid)
    return ({
        'name' : student.name,
        'degree' : student.degree,
        'resume' : student.resume,
        'cgpa' : student.cgpa,
        'gender' : student.gender,
    })
