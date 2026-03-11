# Placement Portal (PPA-V2)

**PROJECT** : MAD II — Modern Application Development II
**TERM** : 26T1
**AUTHOR** : 24f1002594 (24f1002594@ds.study.iitm.ac.in)

A full-stack Placement Portal where **students** discover and apply to placement drives, **companies** post drives and manage applicants, and the **admin** oversees and approves everything — with background jobs for reports, reminders and exports.

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Flask, Flask-SQLAlchemy (SQLite) |
| Auth | Flask-JWT-Extended (JWT, role-based access control) |
| Caching | Redis via Flask-Caching |
| Background Jobs | Celery (Redis broker) + Celery Beat |
| Mail | SMTP (MailHog on `localhost:1025` for development) |
| Frontend | React, React Router, Axios, Vite |
| API Spec | `openapi.yaml` |

## Roles & Features

### Student
- Register/login, maintain profile with degree, CGPA and a **Markdown resume** (rendered with `marked`)
- Browse approved drives, apply (CGPA eligibility enforced, duplicate applications blocked)
- Track application status: `applied → shortlisted → scheduled → selected / rejected`

### Company
- Register/login (requires admin approval before posting)
- Create placement drives with description, preference, minimum CGPA, CTC and deadline
- View applicants, shortlist / schedule / select / reject candidates

### Admin
- Approve or reject companies and drives; flag students/companies (with cascade flagging of related drives/applications)
- Dashboard over all students, companies, drives and applications
- Trigger CSV export of student data (async via Celery)

## Background Jobs (Celery)

- `download_student_data` — user-triggered async CSV export of student data
- `application_update` — email notification to students on application status change
- `deadline` — daily scheduled reminder for approaching drive deadlines
- `admin_report` — monthly activity report mailed to the admin

## Data Models

`User` (id, email, password, role) → `Student` / `Company` profiles, `Drive` (company, title, min CGPA, CTC, deadline, status), `Application` (composite key of drive + student, status timeline).

## Project Structure

```
├── backend/
│   ├── app.py                  # Flask app factory, Celery + cache init, beat schedule
│   ├── celery_config.py
│   ├── seed.py                 # Database seeding
│   └── application/
│       ├── config.py           # App configuration
│       ├── database.py         # SQLAlchemy instance
│       ├── models.py           # User, Student, Company, Drive, Application
│       ├── routes.py           # REST API endpoints
│       ├── security.py         # JWT setup
│       ├── cache.py            # Redis cache instance
│       ├── celery_init.py      # Celery factory
│       ├── tasks.py            # Background jobs
│       └── funcs/              # Role-wise business logic
├── frontend/
│   └── src/
│       ├── routes.js           # React Router
│       └── components/         # Login, Register, Admin/Student/Company pages, Drives
├── openapi.yaml                # API documentation
└── requirements.txt
```

## Local Setup

### Prerequisites
Python 3.12+, Node.js, Redis, MailHog (or any SMTP server on `localhost:1025`)

### Backend
```bash
python3 -m venv .env
source .env/bin/activate
pip install -r requirements.txt

cd backend
python app.py                # Flask server (seeds DB on first run)
```

### Celery worker & beat (separate terminals, from `backend/`)
```bash
celery -A app:celery worker --loglevel=info
celery -A app:celery beat --loglevel=info
```

### Frontend
```bash
cd frontend
npm install
npm run dev                  # Vite dev server
```

### Services
```bash
redis-server                 # cache + Celery broker
mailhog                      # dev SMTP: UI at http://localhost:8025
```

## API

REST API with JWT bearer authentication; role-guarded endpoints for admin, student and company operations. Full specification in [openapi.yaml](openapi.yaml).
