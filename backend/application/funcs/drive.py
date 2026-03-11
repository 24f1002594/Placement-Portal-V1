from ..models import *
from .common import *

from datetime import datetime, timezone

def drive_count():
    return Drive.query.count()

def all_drives(records=None):
    data = []
    for drive in records if records is not None else Drive.query.all():
        data.append({
            'id' : drive.id,
            'company_id' : drive.company_id,
            'title' : drive.title,
            'deadline' : drive.deadline,
            'ctc' : drive.ctc,
            'status' : drive.status,
            'applicant_count': len(drive.applicants),
        })
    return data

def active_drive(did):
    drive = db.session.get(Drive, did)
    if drive and drive.status == 'approved':
        return True
    return False

def new_drive(cid, id, title, desc, pref, min_cgpa, deadline, ctc, eligible_branches='All', eligible_years='All', drive_date=None):
    if not all([title, desc, deadline]) or min_cgpa is None or ctc is None:
        raise ValueError("Title, description, deadline, CGPA and compensation are required")
    min_cgpa = float(min_cgpa)
    ctc = float(ctc)
    if not 4 <= min_cgpa <= 10 or ctc <= 0:
        raise ValueError("CGPA must be 4–10 and compensation must be positive")
    dt = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
    if dt.tzinfo:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    if dt <= datetime.now(timezone.utc).replace(tzinfo=None):
        raise ValueError("Application deadline must be in the future")
    event_dt = None
    if drive_date:
        event_dt = datetime.fromisoformat(drive_date.replace("Z", "+00:00"))
        if event_dt.tzinfo:
            event_dt = event_dt.astimezone(timezone.utc).replace(tzinfo=None)
        if event_dt.date() < datetime.now(timezone.utc).replace(tzinfo=None).date():
            raise ValueError("Placement drive date cannot be in the past")
    db.session.add(Drive(id = id, company_id = cid, title = title, desc = desc, preference = pref, 
                         min_cgpa = min_cgpa, deadline = dt, ctc = ctc,
                         eligible_branches=eligible_branches or "All", eligible_years=eligible_years or "All",
                         drive_date=event_dt))
    try :
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception(e)

def active_drives():
    data = []
    drives = Drive.query.filter(
        Drive.status == "approved",
        Drive.deadline >= datetime.now(timezone.utc).replace(tzinfo=None),
    ).all()
    for drive in drives:
        data.append({
            'id' : drive.id,
            'company_name' : drive.company.name,
            'title' : drive.title,
            'min_cgpa' : drive.min_cgpa,
            'drive_date': drive.drive_date,
            'deadline' : drive.deadline,
            'eligible_branches': drive.eligible_branches or 'All',
            'eligible_years': drive.eligible_years or 'All',
            'preference': drive.preference,
            'ctc': drive.ctc,
        })
    return data

def get_drive(id):
    drive = db.session.get(Drive, id)
    if not drive:
        return None
    return {
        'id' : drive.id,
        'title' : drive.title,
        'desc' : drive.desc,
        'preference' : drive.preference,
        'eligible_branches': drive.eligible_branches or 'All',
        'eligible_years': drive.eligible_years or 'All',
        'min_cgpa' : drive.min_cgpa,
        'drive_date': drive.drive_date,
        'deadline' : drive.deadline,
        'ctc' : drive.ctc,
        'company_name' : drive.company.name,
        'company_website' : drive.company.website
    }

def drive_applicants(id):
    drive = db.session.get(Drive, id)
    data = []
    for appl in drive.applicants:
        form = db.session.get(Application, (id, appl.id))
        data.append({
            'student_id' : appl.id,
            'name' : appl.name,
            'resume' : appl.resume,
            'resume_filename': appl.resume_filename,
            'gender' : appl.gender,
            'degree' : appl.degree,
            'branch': appl.branch,
            'graduation_year': appl.graduation_year,
            'cgpa' : appl.cgpa,
            'status' : form.status,
            'time' : form.scheduled
        })
    return data

def driveStatus(id, status = "approved"):
    drive = db.session.get(Drive, id)
    if not drive:
        raise ValueError("Drive not found")
    if status not in {"approved", "rejected", "closed", "expired", "cascade_flagged"}:
        raise ValueError("Invalid drive status")
    try :
        if drive.status not in ["expired", "closed", 'cascade_flagged', 'rejected']:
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
