# Placement Portal Application — V2

## Student and project details

**Student:** Krishna Kumar  
**Student ID:** 24f1002594  
**Email:** 24f1002594@ds.study.iitm.ac.in  
**Project:** Placement Portal Application (PPA), V2

### Problem statement and approach

Institutes often coordinate recruitment through spreadsheets, email, and manual follow-up. This portal provides one workflow for institute administrators, recruiting companies, and students. It uses role-based access so companies can submit drives for approval, students can apply only to eligible approved drives, and the institute can manage the recruitment process.

The application uses a React single-page interface and a Flask JSON API. Flask-SQLAlchemy defines the SQLite schema in code. On startup, the application creates missing tables and provisions one institute administrator without deleting existing data. JWTs protect role-specific routes. Redis supports expiring API caching and Celery queues; Celery Beat runs deadline reminders and monthly reports. The student, company, and admin dashboards connect to the same API and database.

## Implemented features

- **Institute admin:** dashboard counts; company approve/reject/deactivate actions; drive approve/reject actions; searchable student and company directories; drive queue; application activity list; announcements delivered to student and company notifications.
- **Company:** self-registration and approval state; company profile; drive creation and draft editing with event date, application deadline, branch, CGPA, and graduation-year eligibility; approved-drive closing; per-drive applicant counts; applicant review, bulk shortlist/reject, interview scheduling, offer/selection decisions, resume download, and CSV export.
- **Student:** self-registration; profile editing; approved-drive search and eligibility filters; saved opportunities; API-enforced duplicate, CGPA, branch, year, status, and deadline checks; PDF/Word resume upload; application status/history; withdrawal and offer acceptance/decline.
- **Account recovery:** one-time expiring password reset tokens are stored as hashes; password changes revoke outstanding JWT sessions.
- **Background jobs:** daily email reminders for eligible students with upcoming deadlines; first-of-month HTML activity email to the admin; user-triggered asynchronous application-history CSV export with protected status/download routes and completion notification.
- **Performance and security:** five-minute Redis response cache with mutation invalidation; password hashing; expiring JWTs; server-side validation; company drive ownership checks; student-owned export access; file type and size limits for resumes.

## Frameworks and libraries

| Purpose | Technology |
|---|---|
| UI | React, React DOM, Vite |
| Styling | Bootstrap 5 |
| API | Flask, Flask-CORS |
| Data access | Flask-SQLAlchemy, SQLAlchemy |
| Database | SQLite |
| Authentication | Flask-JWT-Extended, Werkzeug password hashing |
| Cache | Redis, Flask-Caching |
| Batch and scheduled jobs | Celery, Celery Beat, Redis |
| Email and CSV | Python standard library SMTP and CSV modules |

## Database relationships

```mermaid
erDiagram
    USER ||--o| STUDENT : profile
    USER ||--o| COMPANY : profile
    COMPANY ||--o{ DRIVE : creates
    STUDENT ||--o{ APPLICATION : submits
    DRIVE ||--o{ APPLICATION : receives
    STUDENT ||--o{ EXPORT_JOB : requests
```

`User` stores the shared login identity and role. `Student` and `Company` contain role-specific profiles. A company owns placement drives, each with an event date and application deadline. `Application` uses the `(drive_id, student_id)` pair as its primary key, preventing duplicate applications. `ExportJob` records a student's asynchronous CSV export and its status.

## API resource endpoints

All protected endpoints use `Authorization: Bearer <JWT>`.

| Role | Endpoints |
|---|---|
| Authentication | `POST /login`, `GET /whoami`, `POST /password-reset/request`, `POST /password-reset/confirm` |
| Admin | `POST /admin/announcements`, `GET /admin/companies`, `POST /admin/approve_company/{id}`, `POST /admin/reject_company/{id}`, `POST /admin/block_company/{id}`, `GET /admin/drives`, `GET /admin/drive/{id}`, `POST /admin/verify_drive/{id}`, `GET /admin/students`, `POST /admin/flag_student/{id}`, `GET /admin/applications` |
| Student | `POST /student/register`, `POST /student/update`, `GET /student/drives`, `GET /student/drive/{id}`, `POST /student/drive/apply`, `GET /student/applications`, `GET /student/saved`, `POST/DELETE /student/saved/{drive_id}`, `POST /student/applications/{drive_id}/withdraw`, `POST /student/applications/{drive_id}/offer`, `POST /student/resume`, `GET /student/report`, `GET /student/report/status/{id}`, `GET /student/report/{id}` |
| Company | `POST /company/register`, `POST /company/update`, `POST /company/new_drive`, `GET /company/drives`, `PATCH /company/drives/{drive_id}`, `POST /company/drives/{drive_id}/close`, `GET /company/drive/applicant?did={id}`, `POST /company/drive/applicant/update`, `POST /company/drives/{drive_id}/applicants/bulk`, `GET /company/drives/{drive_id}/applicants/export`, `GET /company/drive/{drive_id}/resume/{student_id}` |

## AI/LLM declaration

ChatGPT/Codex was used to review the existing code and assist with the React migration, backend validation and authorization changes, scheduled job implementation, documentation, and report drafting. The project author remains responsible for reviewing the code, understanding the implementation, running the live demonstration, and explaining the design during the viva.

## Presentation video

**Drive link (anyone with the link can view):** *Add the final presentation video link after uploading it to the student Drive.*

Suggested recording order: brief introduction; problem and approach; admin approval workflow; company drive and applicant workflow; student eligibility, application history, and export; scheduled jobs and additional features. Keep the recording within the required 5–10 minute limit.
