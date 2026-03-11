from ..models import *
from .common import *

from datetime import datetime

def drive_count():
    return Drive.query.count()

def all_drives():
    data = []
    for drive in Drive.query.all():
        data.append({
            'id' : drive.id,
            'company_id' : drive.company_id,
            'title' : drive.title,
            'deadline' : drive.deadline,
            'ctc' : drive.ctc,
            'status' : drive.status            
        })
    return data

def active_drive(did):
    drive = Drive.query.get(did)
    if drive.status == 'approved':
        return True
    return False

def new_drive(cid, id, title, desc, pref, min_cgpa, deadline, ctc):
    dt = datetime.fromisoformat(deadline).astimezone(timezone.utc)
    db.session.add(Drive(id = id, company_id = cid, title = title, desc = desc, preference = pref, 
                         min_cgpa = min_cgpa, deadline = dt, ctc = ctc))
    try :
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception(e)

def active_drives():
    data = []
    drives = Drive.query.filter_by(status = "approved").all()
    if len(drives) == 0:
        return None
    for drive in drives:
        data.append({
            'id' : drive.id,
            'company_name' : drive.company.name,
            'title' : drive.title,
            'min_cgpa' : drive.min_cgpa,
            'deadline' : drive.deadline,
        })
    return data

def get_drive(id):
    drive = Drive.query.get(id)
    return {
        'id' : drive.id,
        'title' : drive.title,
        'desc' : drive.desc,
        'preference' : drive.preference,
        'min_cgpa' : drive.min_cgpa,
        'deadline' : drive.deadline,
        'ctc' : drive.ctc,
        'company_name' : drive.company.name,
        'company_website' : drive.company.website
    }

def drive_applicants(id):
    drive = Drive.query.get(id)
    data = []
    for appl in drive.applicants:
        form = Application.query.get((id, appl.id))
        data.append({
            'student_id' : appl.id,
            'name' : appl.name,
            'resume' : appl.resume,
            'gender' : appl.gender,
            'degree' : appl.degree,
            'cgpa' : appl.cgpa,
            'status' : form.status,
            'time' : form.scheduled
        })
    return data

def driveStatus(id, status = "approved"):
    drive = Drive.query.get(id)
    try :
        if drive.status not in ["expired", 'cascade_flagged', 'rejected']:
            drive.status = status
            if status == "expired":
                for appl in drive.applicants:
                    application_status(id, appl.id, 'rejected')
            if status == "cascade_flagged":
                for appl in drive.applicants:
                    application_status(id, appl.id, 'cascade_flagged')

            db.session.commit()
    except Exception as e :
        db.session.rollback()
        raise Exception(e)