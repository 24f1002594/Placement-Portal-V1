from ..models import *
from .student import *
from .drive import *

def apply(did, sid):
    try:
        if active_student(sid) and active_drive(did):
            db.session.add(Application(did, sid))
            db.session.commit()
    except Exception as e:
        db.session.rollback()
        return Exception(e)
    
def get_applicant(sid):
    student = Student.query.get(sid)
    return ({
        'name' : student.name,
        'degree' : student.degree,
        'resume' : student.resume,
        'cgpa' : student.cgpa,
        'gender' : student.gender,
    })
