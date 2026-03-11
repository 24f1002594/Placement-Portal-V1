from ..models import *
from datetime import datetime, timezone

def application_status(did, sid, status='shortlisted', time = None):
    appl = db.session.get(Application, (did, sid))
    if not appl:
        raise ValueError("Application not found")
    try :
        if status != 'cascade_flagged':
            transitions = {
                "applied": {"shortlisted", "rejected", "withdrawn"},
                "shortlisted": {"scheduled", "rejected"},
                "scheduled": {"selected", "offered", "rejected"},
                "offered": {"offer_accepted", "offer_declined"},
            }
            if status not in transitions.get(appl.status, set()):
                raise ValueError("Invalid application status transition")
            if status == "scheduled":
                if not time:
                    raise ValueError("Interview time is required")
                scheduled = datetime.fromisoformat(time.replace("Z", "+00:00"))
                if scheduled.tzinfo is None:
                    scheduled = scheduled.replace(tzinfo=timezone.utc)
                if scheduled <= datetime.now(timezone.utc):
                    raise ValueError("Interview must be scheduled in the future")
                appl.scheduled = scheduled.astimezone(timezone.utc).replace(tzinfo=None)
            appl.status = status

        else :
            appl.status = status
        
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception(e)
