from ..models import *
from .student import *
from .drive import active_drive

def all_applications():
    data = []
    for appl in Application.query.all():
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
    except Exception as e:
        db.session.rollback()
        raise Exception(e)
    
def get_applicant(sid):
    student = Student.query.get(sid)
    return ({
        'name' : student.name,
        'degree' : student.degree,
        'resume' : student.resume,
        'cgpa' : student.cgpa,
        'gender' : student.gender,
    })
