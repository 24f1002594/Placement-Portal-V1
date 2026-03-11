from ..models import *
from .drive import driveStatus
from werkzeug.security import generate_password_hash

def company_count():
    return Company.query.count()

def all_companies():
    data = []
    for comp in Company.query.all():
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
    comp = Company.query.get(cid)
    if comp.status == "approved":
        return True
    return False

def getCompany(id):
    comp = Company.query.get(id)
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
    try: 
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception("e")
    db.session.add(Company(id = id, name = name, website = website, poc = poc))
    db.session.commit()
    return id

def edit_company(id, email=None, password = None, name=None, website=None, poc=None):
    if not active_company(id):
        return {
            "Not Allowed"
        }, 403
    comp = Company.query.get(id)
    if not comp:
        raise Exception("Company Not Found")
    
    data = {
        'email' : email, 
        'password' : password, 
        'name' : name, 
        'website' : website, 
        'poc' : poc
    }    
    for prop in data.keys():
        if data[prop] != None:
            if prop == 'password':
                comp.user.password = generate_password_hash(data[prop])  ## Hash Passwords
            if prop == 'email':
                comp.user.email = data[prop]
            setattr(comp, prop, data[prop])
    try: 
        db.session.commit()
        print(data)
        print("Done")
        print(getCompany(id))
    except Exception as e:
        db.session.rollback()
        raise Exception("e")
    

def company_status(id, status = 'approved'):
    comp = Company.query.get(id)
    try : 
        comp.status = status
        if status == 'flagged':
            for drive in comp.drives:
                driveStatus(drive.id, 'cascade_flagged')
        db.session.commit()
    except Exception as e:
        db.session.commit()
        raise Exception(e)

def company_drives(id):
    if not active_company(id):
        return {
            "Not Allowed"
        }, 403
    comp = Company.query.get(id)
    if not comp :
        return None
    
    data = []
    for drive in comp.drives:
        data.append({
            'id' : drive.id,
            'title' : drive.title,
            'desc' : drive.desc,
            'deadline' : drive.deadline,
            'ctc' : drive.ctc,
            'status' : drive.status            
        })
    return data

def company_data(cid):
    comp = Company.query.get(cid)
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
