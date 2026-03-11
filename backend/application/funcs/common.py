from ..models import *
from datetime import datetime

def application_status(did, sid, status='shortlisted', time = None):
    appl = Application.query.get((did, sid))
    try :
        if status != 'cascade_flagged':
            if appl.status not in ["selected", 'rejected']:
                if appl.status == 'scheduled':
                    if status in ["selected", 'rejected']:
                        appl.status = status
                if appl.status == 'applied':
                    if status in ["shortlisted", 'rejected']:
                        appl.status = status
                if appl.status == 'shortlisted':
                    if status in ["scheduled", 'rejected']:
                        appl.status = status
                        if status == "scheduled":
                            appl.scheduled = datetime.fromisoformat(time).astimezone(timezone.utc)

        else :
            appl.status = status
        
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception(e)