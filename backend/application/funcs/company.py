from ..models import *
from .drive import drive_status

def all_companies():
    data = []
    for comp in Company.query.all():
        data.append({
            "id" : comp.id,
            "name" : comp.name,
            "website" : comp.website,
            "poc" : comp.poc,
            "status" : comp.status
        })
    return data

def get_company(id):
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
    db.session.add(User(id = id, email = email, password = password, role = "company"))
    try: 
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception("e")
    db.session.add(Company(id = id, name = name, website = website, poc = poc))
    db.session.commit()
    return id

def edit_company(id, email=None, password = None, name=None, website=None, poc=None):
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
        if not data[prop]:
            if prop == 'password':
                comp.user.password = data[prop]  ## Hash Passwords
            if prop == 'email':
                comp.user.email = data[prop]
            comp.prop = data[prop]
    try: 
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception("e")
    

def company_status(id, status = 'approved'):
    comp = Company.query.get(id)
    try : 
        comp.status = status
        if status == 'flagged':
            for drive in comp.drives:
                drive_status(drive.id, 'cascade_flagged')
        db.session.commit()
    except Exception as e:
        db.session.commit()
        raise Exception(e)

def company_drives(id):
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