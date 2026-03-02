from ..models import *

def apply(did, sid):
    try:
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

def application_status(did, sid, status='shortlisted'):
    appl = Application.query.get((did, sid))
    try :
        if status != 'cascade_flagged':
            if appl.status not in ["selected", 'rejected']:
                appl.status = status

        else :
            appl.status = status
        
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception(e)