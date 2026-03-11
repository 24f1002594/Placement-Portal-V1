from ..models import *
from .drive import driveStatus
from werkzeug.security import generate_password_hash

def company_count():
    return Company.query.count()

def all_companies(records=None):
    data = []
    for comp in records if records is not None else Company.query.all():
        data.append({
            "id" : comp.id,
            "name" : comp.name,
            "email" : comp.user.email,
            "website" : comp.website,
            "poc" : comp.poc,
            "status" : comp.status
        })
    return data

def active_company(cid):
    comp = db.session.get(Company, cid)
    if comp and comp.status == "approved":
        return True
    return False

def getCompany(id):
    comp = db.session.get(Company, id)
    if not comp :
        return comp
    return {
            "id" : comp.id,
            "email" : comp.user.email,
            "name" : comp.name,
            "website" : comp.website,
            "poc" : comp.poc,
            "status" : comp.status
        }

def new_company(id, email, password, name, website, poc):
    db.session.add(User(id = id, email = email, password = generate_password_hash(password), role = "company"))
    db.session.add(Company(id = id, name = name, website = website, poc = poc))
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception("Company registration failed") from e
    return id

def edit_company(id, email=None, password = None, name=None, website=None, poc=None):
    if not active_company(id):
        return {
            "Not Allowed"
        }, 403
    comp = db.session.get(Company, id)
    if not comp:
        raise Exception("Company Not Found")
    if email and email != comp.user.email and User.query.filter_by(email=email).first():
        raise ValueError("Email already in use")
    for prop, value in {'name': name, 'website': website, 'poc': poc}.items():
        if value is not None:
            setattr(comp, prop, value)
    if email:
        comp.user.email = email
    if password:
        comp.user.password = generate_password_hash(password)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    

def company_status(id, status = 'approved'):
    comp = db.session.get(Company, id)
    if not comp:
        raise ValueError("Company not found")
    if status not in {"approved", "rejected", "flagged", "unapproved"}:
        raise ValueError("Invalid company status")
    try:
        comp.status = status
        if status == 'flagged':
            for drive in comp.drives:
                driveStatus(drive.id, 'cascade_flagged')
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

def company_drives(id):
    if not active_company(id):
        return {
            "Not Allowed"
        }, 403
    comp = db.session.get(Company, id)
    if not comp :
        return None
    
    data = []
    for drive in comp.drives:
        data.append({
            'id' : drive.id,
            'title' : drive.title,
            'desc' : drive.desc,
            'preference': drive.preference,
            'min_cgpa': drive.min_cgpa,
            'drive_date': drive.drive_date,
            'deadline' : drive.deadline,
            'ctc' : drive.ctc,
            'status' : drive.status,
            'applicant_count': len(drive.applicants),
            'eligible_branches': drive.eligible_branches or 'All',
            'eligible_years': drive.eligible_years or 'All',
        })
    return data

def company_data(cid):
    comp = db.session.get(Company, cid)
    drives = comp.drives
    applicants = 0
    for drive in drives:
        applicants += len(drive.applicants)
    avg = 0
    if len(drives) != 0:
        avg = round(applicants / len(drives), 2)
    return {
        "drive" : len(drives),
        "avg_applicants" : avg
    }
